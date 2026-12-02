using System.ComponentModel.DataAnnotations;

namespace FoodDelivery.Api.Contracts.EventRecommendations;

public sealed class EventRecommendationRequest
{
    [Range(typeof(decimal), "0.01", "1000000")]
    public decimal Budget { get; init; }

    [Required, StringLength(120, MinimumLength = 2)]
    public string City { get; init; } = string.Empty;
}
