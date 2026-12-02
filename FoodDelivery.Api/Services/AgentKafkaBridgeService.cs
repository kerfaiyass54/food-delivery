using System.Text.Json;
using Confluent.Kafka;
using FoodDelivery.Api.Data;
using Microsoft.EntityFrameworkCore;

namespace FoodDelivery.Api.Services;

/// <summary>
/// Bridges the Python recommendation agents to the existing PostgreSQL source of truth.
/// Each request is answered on its own reply topic and echoes both correlation identifiers.
/// </summary>
public sealed class AgentKafkaBridgeService : BackgroundService
{
    private readonly IConfiguration _configuration;
    private readonly IServiceScopeFactory _scopeFactory;
    private readonly ILogger<AgentKafkaBridgeService> _logger;

    public AgentKafkaBridgeService(
        IConfiguration configuration,
        IServiceScopeFactory scopeFactory,
        ILogger<AgentKafkaBridgeService> logger)
    {
        _configuration = configuration;
        _scopeFactory = scopeFactory;
        _logger = logger;
    }

    protected override async Task ExecuteAsync(CancellationToken stoppingToken)
    {
        var menuRequestTopic = _configuration["Kafka:MenuRequestTopic"] ?? "food.menu.lookup.requests";
        var menuResponseTopic = _configuration["Kafka:MenuResponseTopic"] ?? "food.menu.lookup.responses";
        var budgetRequestTopic = _configuration["Kafka:BudgetRequestTopic"] ?? "food.budget.quantity.requests";
        var budgetResponseTopic = _configuration["Kafka:BudgetResponseTopic"] ?? "food.budget.quantity.responses";
        var bootstrapServers = _configuration["Kafka:BootstrapServers"] ?? "localhost:9092";

        var consumerConfig = new ConsumerConfig
        {
            BootstrapServers = bootstrapServers,
            GroupId = _configuration["Kafka:GroupId"] ?? "food-delivery-agent-bridge",
            ClientId = "food-delivery-agent-bridge",
            AutoOffsetReset = AutoOffsetReset.Earliest,
            EnableAutoCommit = false
        };

        using var consumer = new ConsumerBuilder<Ignore, string>(consumerConfig).Build();
        using var producer = new ProducerBuilder<Null, string>(
            new ProducerConfig { BootstrapServers = bootstrapServers, ClientId = "food-delivery-agent-bridge-producer" }
        ).Build();

        consumer.Subscribe(new[] { menuRequestTopic, budgetRequestTopic });
        _logger.LogInformation("Agent Kafka bridge subscribed to {MenuTopic} and {BudgetTopic}",
            menuRequestTopic, budgetRequestTopic);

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
                _logger.LogError(exception, "Kafka agent request could not be consumed");
                continue;
            }
            catch (KafkaException exception)
            {
                _logger.LogWarning(exception, "Kafka broker is temporarily unavailable; retrying");
                await Task.Delay(TimeSpan.FromSeconds(1), stoppingToken);
                continue;
            }

            if (message is null) continue;
            try
            {
                using var document = JsonDocument.Parse(message.Message.Value);
                var root = document.RootElement;
                var correlationId = RequiredString(root, "correlationId");
                var requestId = RequiredString(root, "requestId");
                var replyTo = RequiredString(root, "replyTo");
                if (replyTo != menuResponseTopic && replyTo != budgetResponseTopic)
                    throw new InvalidOperationException("The reply topic is not an allowed agent response topic.");

                var payload = root.GetProperty("payload");
                object data;
                if (message.Topic == menuRequestTopic && replyTo == menuResponseTopic)
                    data = await GetExistingMealsAsync(payload, stoppingToken);
                else if (message.Topic == budgetRequestTopic && replyTo == budgetResponseTopic)
                    data = await GetClientBudgetAndQuantitiesAsync(payload, stoppingToken);
                else
                    throw new InvalidOperationException("Request topic and reply topic do not match.");

                await PublishAsync(producer, replyTo, new
                {
                    requestId,
                    correlationId,
                    status = "success",
                    data
                }, stoppingToken);
                CommitQuietly(consumer, message);
            }
            catch (Exception exception) when (exception is not OperationCanceledException)
            {
                _logger.LogError(exception, "Failed to process recommendation agent request");
                try
                {
                    using var document = JsonDocument.Parse(message.Message.Value);
                    var root = document.RootElement;
                    var replyTo = RequiredString(root, "replyTo");
                    if (replyTo == menuResponseTopic || replyTo == budgetResponseTopic)
                    {
                        await PublishAsync(producer, replyTo, new
                        {
                            requestId = root.TryGetProperty("requestId", out var requestId) ? requestId.GetString() : null,
                            correlationId = root.TryGetProperty("correlationId", out var correlationId) ? correlationId.GetString() : null,
                            status = "error",
                            error = "The FoodDelivery service could not process this agent request."
                        }, stoppingToken);
                        CommitQuietly(consumer, message);
                    }
                }
                catch (Exception replyException)
                {
                    _logger.LogError(replyException, "Could not publish Kafka agent error response");
                }
            }
        }

        consumer.Close();
    }

    private async Task<object> GetExistingMealsAsync(JsonElement payload, CancellationToken ct)
    {
        var ownerId = payload.GetProperty("ownerId").GetInt32();
        using var scope = _scopeFactory.CreateScope();
        var db = scope.ServiceProvider.GetRequiredService<FoodDeliveryDbContext>();
        var restaurant = await db.Restaurants
            .Include(x => x.OperatingDays).ThenInclude(x => x.Day)
            .Include(x => x.OffDays).ThenInclude(x => x.Day)
            .SingleOrDefaultAsync(x => x.OwnerId == ownerId, ct);
        if (restaurant is null) throw new InvalidOperationException("Owner restaurant was not found.");

        var meals = await db.Products.AsNoTracking()
            .Where(x => x.Chef.RestaurantId == restaurant.Id && x.Stock > 0)
            .OrderBy(x => x.Name)
            .Select(x => new
            {
                x.Id, x.Name, x.Type, x.Stock, x.Price, x.ChefId, x.CookDate
            })
            .ToListAsync(ct);

        return new
        {
            meals,
            restaurantSchedule = new
            {
                timeOpen = restaurant.TimeOpen,
                timeClose = restaurant.TimeClose,
                operatingDays = restaurant.OperatingDays.Select(x => x.Day.Name).ToArray(),
                offDays = restaurant.OffDays.Select(x => x.Day.Name).ToArray()
            }
        };
    }

    private async Task<object> GetClientBudgetAndQuantitiesAsync(JsonElement payload, CancellationToken ct)
    {
        var clientId = payload.GetProperty("clientId").GetInt32();
        var ownerId = payload.GetProperty("ownerId").GetInt32();
        var peopleCount = payload.GetProperty("peopleCount").GetInt32();

        using var scope = _scopeFactory.CreateScope();
        var db = scope.ServiceProvider.GetRequiredService<FoodDeliveryDbContext>();
        var client = await db.Clients.AsNoTracking().SingleOrDefaultAsync(x => x.Id == clientId, ct);
        if (client is null) throw new InvalidOperationException("Client was not found.");

        var restaurantId = await db.Restaurants.AsNoTracking()
            .Where(x => x.OwnerId == ownerId)
            .Select(x => (int?)x.Id)
            .SingleOrDefaultAsync(ct);
        if (restaurantId is null) throw new InvalidOperationException("Owner restaurant was not found.");

        var products = await db.Products.AsNoTracking()
            .Where(x => x.Chef.RestaurantId == restaurantId && x.Stock > 0 && x.Price.HasValue && x.Price.Value > 0)
            .OrderBy(x => x.Price)
            .ToListAsync(ct);

        var remainingBudget = client.Budget;
        var quantityPlan = new List<object>();
        foreach (var product in products)
        {
            if (product.Price is not decimal price || price <= 0 || remainingBudget < price) continue;
            var affordableQuantity = (int)decimal.Floor(remainingBudget / price);
            var quantity = Math.Min(Math.Min(product.Stock, peopleCount), affordableQuantity);
            if (quantity <= 0) continue;

            var lineTotal = price * quantity;
            quantityPlan.Add(new
            {
                productId = product.Id,
                productName = product.Name,
                quantity,
                unitPrice = price,
                lineTotal
            });
            remainingBudget -= lineTotal;
        }

        return new
        {
            clientId = client.Id,
            budget = client.Budget,
            currency = "EUR",
            weight = client.Weight,
            clientStatus = client.Status.ToString(),
            quantityPlan,
            estimatedTotal = client.Budget - remainingBudget,
            remainingBudget
        };
    }

    private void CommitQuietly(IConsumer<Ignore, string> consumer, ConsumeResult<Ignore, string> message)
    {
        try { consumer.Commit(message); }
        catch (KafkaException exception) { _logger.LogWarning(exception, "Kafka offset commit failed; the request may be replayed."); }
    }

    private static string RequiredString(JsonElement element, string propertyName)
    {
        if (!element.TryGetProperty(propertyName, out var value) ||
            string.IsNullOrWhiteSpace(value.GetString()))
            throw new InvalidOperationException($"Missing required property: {propertyName}.");
        return value.GetString()!;
    }

    private static async Task PublishAsync(
        IProducer<Null, string> producer,
        string topic,
        object response,
        CancellationToken ct)
    {
        var json = JsonSerializer.Serialize(response);
        await producer.ProduceAsync(topic, new Message<Null, string> { Value = json }, ct);
    }
}
