using FoodDelivery.Api.Contracts.Commerce;

namespace FoodDelivery.Api.Services;

public interface IOwnerOrderService
{
    Task<ServiceResult<IReadOnlyList<OwnerOrderDto>>> GetRestaurantOrdersAsync(
        int ownerId, string? status, CancellationToken ct);
}
