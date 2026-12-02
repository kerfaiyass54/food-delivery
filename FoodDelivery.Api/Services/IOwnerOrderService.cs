using FoodDelivery.Api.Contracts.Commerce;

namespace FoodDelivery.Api.Services;

public interface IOwnerOrderService
{
    Task<ServiceResult<IReadOnlyList<OrderDto>>> GetRestaurantOrdersAsync(
        int ownerId, string? status, CancellationToken ct);
}
