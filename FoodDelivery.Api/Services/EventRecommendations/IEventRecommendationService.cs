using FoodDelivery.Api.Contracts.EventRecommendations;

namespace FoodDelivery.Api.Services.EventRecommendations;

public interface IEventRecommendationService
{
    Task PublishRequestAsync(int clientId, decimal budget, string city, CancellationToken cancellationToken);
    Task<EventRecommendationResponse> GetLatestAsync(int clientId, int limit, CancellationToken cancellationToken);
}
