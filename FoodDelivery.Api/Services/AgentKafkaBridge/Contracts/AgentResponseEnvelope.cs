namespace FoodDelivery.Api.Services.AgentKafkaBridge.Contracts;

public sealed record AgentResponseEnvelope(
    string RequestId,
    string CorrelationId,
    string Status,
    object? Data = null,
    string? Error = null);
