using FoodDelivery.Api.Contracts.Commerce;

namespace FoodDelivery.Api.Services;

public interface IDeliveryManSearchService
{
    Task<ServiceResult<IReadOnlyList<DeliveryManSearchDto>>> SearchAsync(
        int ownerId, string? search, bool availableOnly, CancellationToken ct);
}
