using System.Text.Json;
using Confluent.Kafka;
using FoodDelivery.Api.Services.AgentKafkaBridge.Contracts;

namespace FoodDelivery.Api.Services.AgentKafkaBridge.Kafka;

public sealed class KafkaAgentResponsePublisher : IAgentResponsePublisher
{
    private static readonly JsonSerializerOptions JsonOptions = new(JsonSerializerDefaults.Web);
    private readonly IProducer<Null, string> _producer;

    public KafkaAgentResponsePublisher(IProducer<Null, string> producer) => _producer = producer;

    public async Task PublishAsync(string topic, AgentResponseEnvelope response, CancellationToken cancellationToken)
    {
        var message = new Message<Null, string> { Value = JsonSerializer.Serialize(response, JsonOptions) };
        await _producer.ProduceAsync(topic, message, cancellationToken);
    }
}
