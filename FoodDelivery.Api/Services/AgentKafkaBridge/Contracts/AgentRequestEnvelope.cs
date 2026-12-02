using System.Text.Json;

namespace FoodDelivery.Api.Services.AgentKafkaBridge.Contracts;

public sealed class AgentRequestEnvelope
{
    public string RequestId { get; init; } = string.Empty;
    public string CorrelationId { get; init; } = string.Empty;
    public string ReplyTo { get; init; } = string.Empty;
    public int? CommandId { get; init; }
    public JsonElement Payload { get; init; }
}
