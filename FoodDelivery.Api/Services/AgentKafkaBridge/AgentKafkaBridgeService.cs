using System.Text.Json;
using Confluent.Kafka;
using FoodDelivery.Api.Services.AgentKafkaBridge.Contracts;
using FoodDelivery.Api.Services.AgentKafkaBridge.Kafka;
using FoodDelivery.Api.Security;

namespace FoodDelivery.Api.Services.AgentKafkaBridge;

public sealed class AgentKafkaBridgeService : BackgroundService
{
    private static readonly JsonSerializerOptions JsonOptions = new(JsonSerializerDefaults.Web);
    private readonly IConfiguration _configuration;
    private readonly IHostEnvironment _environment;
    private readonly AgentRequestDispatcher _dispatcher;
    private readonly IAgentResponsePublisher _publisher;
    private readonly ILogger<AgentKafkaBridgeService> _logger;

    public AgentKafkaBridgeService(IConfiguration configuration, IHostEnvironment environment, AgentRequestDispatcher dispatcher,
        IAgentResponsePublisher publisher, ILogger<AgentKafkaBridgeService> logger)
    {
        _configuration = configuration;
        _environment = environment;
        _dispatcher = dispatcher;
        _publisher = publisher;
        _logger = logger;
    }

    protected override async Task ExecuteAsync(CancellationToken stoppingToken)
    {
        var bootstrapServers = _configuration["Kafka:BootstrapServers"] ?? "localhost:9092";
        var menuTopic = _configuration["Kafka:MenuRequestTopic"] ?? "food.menu.lookup.requests";
        var budgetTopic = _configuration["Kafka:BudgetRequestTopic"] ?? "food.budget.quantity.requests";

        var consumerConfig = new ConsumerConfig
        {
            BootstrapServers = bootstrapServers,
            GroupId = _configuration["Kafka:GroupId"] ?? "food-delivery-agent-bridge",
            ClientId = "food-delivery-agent-bridge",
            AutoOffsetReset = AutoOffsetReset.Earliest,
            EnableAutoCommit = false,
            AllowAutoCreateTopics = false
        };

        consumerConfig.ApplyKafkaSecurity(_configuration, _environment);
        using var consumer = new ConsumerBuilder<Ignore, string>(consumerConfig).Build();
        consumer.Subscribe(new[] { menuTopic, budgetTopic });
        _logger.LogInformation("Agent bridge subscribed to {MenuTopic} and {BudgetTopic}", menuTopic, budgetTopic);

        while (!stoppingToken.IsCancellationRequested)
        {
            ConsumeResult<Ignore, string>? message;
            try
            {
                message = consumer.Consume(stoppingToken);
            }
            catch (OperationCanceledException)
            {
                break;
            }
            catch (ConsumeException exception)
            {
                _logger.LogError(exception, "Failed to consume an agent request.");
                continue;
            }
            catch (KafkaException exception)
            {
                _logger.LogWarning(exception, "Kafka is temporarily unavailable; retrying.");
                await Task.Delay(TimeSpan.FromSeconds(1), stoppingToken);
                continue;
            }

            if (message is null) continue;
            try
            {
                var request = JsonSerializer.Deserialize<AgentRequestEnvelope>(message.Message.Value, JsonOptions);
                if (request is null)
                {
                    _logger.LogWarning("Ignored an empty Kafka request on {Topic}.", message.Topic);
                    consumer.Commit(message);
                    continue;
                }

                var response = await _dispatcher.DispatchAsync(message.Topic, request, stoppingToken);
                var responseTopic = request.ReplyTo;
                var allowedMenuReply = _configuration["Kafka:MenuResponseTopic"] ?? "food.menu.lookup.responses";
                var allowedBudgetReply = _configuration["Kafka:BudgetResponseTopic"] ?? "food.budget.quantity.responses";
                if (responseTopic != allowedMenuReply && responseTopic != allowedBudgetReply)
                {
                    _logger.LogWarning("Rejected untrusted reply topic {ReplyTopic}.", responseTopic);
                    consumer.Commit(message);
                    continue;
                }

                await _publisher.PublishAsync(responseTopic, response, stoppingToken);
                consumer.Commit(message);
            }
            catch (JsonException exception)
            {
                _logger.LogError(exception, "Ignored malformed agent request from {Topic}.", message.Topic);
                consumer.Commit(message);
            }
            catch (OperationCanceledException) when (stoppingToken.IsCancellationRequested)
            {
                break;
            }
            catch (Exception exception)
            {
                _logger.LogError(exception, "Agent request processing failed; offset remains uncommitted for retry.");
                await Task.Delay(TimeSpan.FromSeconds(1), stoppingToken);
            }
        }

        consumer.Close();
    }
}
