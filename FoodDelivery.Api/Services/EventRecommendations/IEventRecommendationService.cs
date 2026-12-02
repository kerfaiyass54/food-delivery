using FoodDelivery.Api.Contracts.EventRecommendations;

namespace FoodDelivery.Api.Services.EventRecommendations;

public interface IEventRecommendationService
{
    Task PublishRequestAsync(int clientId, EventRecommendationRequest request, CancellationToken cancellationToken);
    Task<EventRecommendationResponse> GetLatestAsync(int clientId, int limit, CancellationToken cancellationToken);
}
