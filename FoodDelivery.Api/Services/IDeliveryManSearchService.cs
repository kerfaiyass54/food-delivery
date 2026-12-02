using FoodDelivery.Api.Contracts.Commerce;

namespace FoodDelivery.Api.Services;

public interface IDeliveryManSearchService
{
    Task<ServiceResult<IReadOnlyList<DeliveryManDto>>> SearchAsync(
        int ownerId, string? search, bool availableOnly, CancellationToken ct);
}
