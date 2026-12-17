using System.Net;
using System.Net.Http.Json;
using System.Net.Http.Headers;
using Microsoft.AspNetCore.Http;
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
    private readonly IHttpContextAccessor _httpContextAccessor;
    private readonly IHostEnvironment _environment;

    public EventRecommendationService(IProducer<string, string> producer,
        IHttpClientFactory httpClientFactory, IConfiguration configuration, IHttpContextAccessor httpContextAccessor, IHostEnvironment environment)
    {
        _producer = producer;
        _httpClientFactory = httpClientFactory;
        _configuration = configuration;
        _httpContextAccessor = httpContextAccessor;
        _environment = environment;
    }

    public async Task PublishRequestAsync(int clientId, decimal budget, string city,
        CancellationToken cancellationToken)
    {
        var envelope = new
        {
            messageId = Guid.NewGuid().ToString(),
            correlationId = Guid.NewGuid().ToString(),
            messageType = "EventRecommendationRequested",
            version = 1,
            occurredAt = DateTimeOffset.UtcNow,
            payload = new { clientId, budget, city }
        };
        var topic = _configuration["Kafka:EventRecommendationRequestTopic"]
                    ?? "event.recommendation.requests";
        await _producer.ProduceAsync(topic, new Message<string, string>
        {
            Key = clientId.ToString(),
            Value = JsonSerializer.Serialize(envelope)
        }, cancellationToken);
    }

    public async Task<EventRecommendationResponse> GetLatestAsync(int clientId, int limit,
        CancellationToken cancellationToken)
    {
        var baseUrl = _configuration["EventRecommendation:BaseUrl"] ?? "http://localhost:8022";
        var allowInsecureHttp = _configuration.GetValue<bool>("EventRecommendation:AllowInsecureHttp");
        if (!_environment.IsDevelopment() && !allowInsecureHttp &&
            (!Uri.TryCreate(baseUrl, UriKind.Absolute, out var serviceUri) || serviceUri.Scheme != Uri.UriSchemeHttps))
            throw new InvalidOperationException("Event recommendation service must use HTTPS outside development.");
        var client = _httpClientFactory.CreateClient("EventRecommendation");
        var bearer = _httpContextAccessor.HttpContext?.Request.Headers["Authorization"].ToString();
        if (string.IsNullOrWhiteSpace(bearer))
            throw new UnauthorizedAccessException("A validated user access token is required for delegated recommendation access.");
        client.DefaultRequestHeaders.Authorization = AuthenticationHeaderValue.Parse(bearer);
        using var response = await client.GetAsync(
            $"{baseUrl.TrimEnd('/')}/api/v1/clients/{clientId}/suggestions?limit={limit}",
            cancellationToken);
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
