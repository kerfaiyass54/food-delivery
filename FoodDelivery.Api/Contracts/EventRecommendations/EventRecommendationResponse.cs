namespace FoodDelivery.Api.Contracts.EventRecommendations;

public sealed record EventRecommendationResponse(
    int ClientId,
    IReadOnlyList<EventSuggestionResponse> Suggestions);

public sealed record EventSuggestionResponse(
    int EventId,
    string EventName,
    string EventDate,
    string EventHour,
    string Theme,
    int RestaurantId,
    string RestaurantName,
    string RestaurantAddress,
    decimal TicketPrice,
    double Score,
    string Reason);
