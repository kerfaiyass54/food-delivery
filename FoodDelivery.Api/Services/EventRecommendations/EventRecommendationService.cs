using System.Net;
using System.Net.Http.Json;
using System.Text.Json;
using System.Text.Json.Serialization;
using Confluent.Kafka;
using FoodDelivery.Api.Contracts.EventRecommendations;

namespace FoodDelivery.Api.Services.EventRecommendations;

public sealed class EventRecommendationService : IEventRecommendationService
{
    private readonly IProducer<string, string> _producer;
    private readonly IHttpClientFactory _httpClientFactory;
    private readonly IConfiguration _configuration;

    public EventRecommendationService(IProducer<string, string> producer,
        IHttpClientFactory httpClientFactory, IConfiguration configuration)
    {
        _producer = producer;
        _httpClientFactory = httpClientFactory;
        _configuration = configuration;
    }

    public async Task PublishRequestAsync(int clientId, EventRecommendationRequest request,
        CancellationToken cancellationToken)
    {
        var messageId = Guid.NewGuid().ToString();
        var envelope = new
        {
            messageId,
            correlationId = Guid.NewGuid().ToString(),
            messageType = "EventRecommendationRequested",
            version = 1,
            occurredAt = DateTimeOffset.UtcNow,
            payload = new { clientId, budget = request.Budget, city = request.City.Trim() }
        };
        var topic = _configuration["Kafka:EventRecommendationRequestTopic"]
                    ?? "event.recommendation.requests";
        var message = new Message<string, string>
        {
            Key = clientId.ToString(),
            Value = JsonSerializer.Serialize(envelope)
        };
        await _producer.ProduceAsync(topic, message, cancellationToken);
    }

    public async Task<EventRecommendationResponse> GetLatestAsync(int clientId, int limit,
        CancellationToken cancellationToken)
    {
        var baseUrl = _configuration["EventRecommendation:BaseUrl"] ?? "http://localhost:8022";
        var client = _httpClientFactory.CreateClient("EventRecommendation");
        using var response = await client.GetAsync(
            $"{baseUrl.TrimEnd('/')}/api/v1/clients/{clientId}/suggestions?limit={limit}",
            cancellationToken);
        if (response.StatusCode == HttpStatusCode.NotFound)
            return new EventRecommendationResponse(clientId, Array.Empty<EventSuggestionResponse>());
        response.EnsureSuccessStatusCode();

        var result = await response.Content.ReadFromJsonAsync<PythonSuggestionEnvelope>(
            cancellationToken: cancellationToken);
        var suggestions = result?.Suggestions?.Select(item => new EventSuggestionResponse(
            item.EventId, item.EventName, item.EventDate, item.EventHour, item.Theme,
            item.RestaurantId, item.RestaurantName, item.RestaurantAddress,
            item.TicketPrice, item.Score, item.Reason)).ToList()
            ?? new List<EventSuggestionResponse>();
        return new EventRecommendationResponse(clientId, suggestions);
    }

    private sealed class PythonSuggestionEnvelope
    {
        [JsonPropertyName("suggestions")]
        public List<PythonSuggestion> Suggestions { get; init; } = new();
    }

    private sealed class PythonSuggestion
    {
        [JsonPropertyName("event_id")] public int EventId { get; init; }
        [JsonPropertyName("event_name")] public string EventName { get; init; } = string.Empty;
        [JsonPropertyName("event_date")] public string EventDate { get; init; } = string.Empty;
        [JsonPropertyName("event_hour")] public string EventHour { get; init; } = string.Empty;
        [JsonPropertyName("theme")] public string Theme { get; init; } = string.Empty;
        [JsonPropertyName("restaurant_id")] public int RestaurantId { get; init; }
        [JsonPropertyName("restaurant_name")] public string RestaurantName { get; init; } = string.Empty;
        [JsonPropertyName("restaurant_address")] public string RestaurantAddress { get; init; } = string.Empty;
        [JsonPropertyName("ticket_price")] public decimal TicketPrice { get; init; }
        [JsonPropertyName("score")] public double Score { get; init; }
        [JsonPropertyName("reason")] public string Reason { get; init; } = string.Empty;
    }
}
