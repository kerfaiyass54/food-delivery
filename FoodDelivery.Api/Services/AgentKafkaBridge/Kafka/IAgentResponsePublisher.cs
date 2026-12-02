using FoodDelivery.Api.Services.AgentKafkaBridge.Contracts;

namespace FoodDelivery.Api.Services.AgentKafkaBridge.Kafka;

public interface IAgentResponsePublisher
{
    Task PublishAsync(string topic, AgentResponseEnvelope response, CancellationToken cancellationToken);
}
