using FoodDelivery.Api.Contracts.Commerce;

namespace FoodDelivery.Api.Services;

public interface IOwnerDeliveryService
{
    Task<ServiceResult<IReadOnlyList<DeliveryDto>>> GetAllAsync(int ownerId, CancellationToken ct);
    Task<ServiceResult<DeliveryDto>> CreateAsync(int ownerId, int foodOrderId, int deliveryManId, CancellationToken ct);
    Task<ServiceResult<DeliveryDto>> UpdateStatusAsync(int ownerId, int deliveryId, string status, CancellationToken ct);
}
