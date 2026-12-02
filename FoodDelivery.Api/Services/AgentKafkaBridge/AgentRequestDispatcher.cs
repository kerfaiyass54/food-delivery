using FoodDelivery.Api.Services.AgentKafkaBridge.Contracts;
using FoodDelivery.Api.Services.AgentKafkaBridge.Handlers;

namespace FoodDelivery.Api.Services.AgentKafkaBridge;

public sealed class AgentRequestDispatcher
{
    private readonly IServiceScopeFactory _scopeFactory;
    private readonly IConfiguration _configuration;
    private readonly ILogger<AgentRequestDispatcher> _logger;

    public AgentRequestDispatcher(IServiceScopeFactory scopeFactory, IConfiguration configuration,
        ILogger<AgentRequestDispatcher> logger)
    {
        _scopeFactory = scopeFactory;
        _configuration = configuration;
        _logger = logger;
    }

    public async Task<AgentResponseEnvelope> DispatchAsync(string requestTopic, AgentRequestEnvelope request,
        CancellationToken cancellationToken)
    {
        try
        {
            ValidateEnvelope(request);
            var menuRequest = _configuration["Kafka:MenuRequestTopic"] ?? "food.menu.lookup.requests";
            var menuResponse = _configuration["Kafka:MenuResponseTopic"] ?? "food.menu.lookup.responses";
            var budgetRequest = _configuration["Kafka:BudgetRequestTopic"] ?? "food.budget.quantity.requests";
            var budgetResponse = _configuration["Kafka:BudgetResponseTopic"] ?? "food.budget.quantity.responses";

            using var scope = _scopeFactory.CreateScope();
            object data;
            if (requestTopic == menuRequest && request.ReplyTo == menuResponse)
            {
                data = await scope.ServiceProvider.GetRequiredService<IMenuLookupHandler>()
                    .HandleAsync(request.Payload, cancellationToken);
            }
            else if (requestTopic == budgetRequest && request.ReplyTo == budgetResponse)
            {
                data = await scope.ServiceProvider.GetRequiredService<IClientBudgetHandler>()
                    .HandleAsync(request.Payload, cancellationToken);
            }
            else
            {
                throw new InvalidOperationException("Kafka request topic and reply topic do not match an allowed agent route.");
            }

            return new AgentResponseEnvelope(request.RequestId, request.CorrelationId, "success", data);
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            _logger.LogError(exception, "Agent request {RequestId} failed on topic {Topic}",
                request.RequestId, requestTopic);
            return new AgentResponseEnvelope(
                request.RequestId, request.CorrelationId, "error", Error: "The FoodDelivery API could not process this agent request.");
        }
    }

    private static void ValidateEnvelope(AgentRequestEnvelope request)
    {
        if (string.IsNullOrWhiteSpace(request.RequestId))
            throw new InvalidOperationException("requestId is required.");
        if (string.IsNullOrWhiteSpace(request.CorrelationId))
            throw new InvalidOperationException("correlationId is required.");
        if (string.IsNullOrWhiteSpace(request.ReplyTo))
            throw new InvalidOperationException("replyTo is required.");
        if (request.Payload.ValueKind != System.Text.Json.JsonValueKind.Object)
            throw new InvalidOperationException("payload must be a JSON object.");
    }
}
