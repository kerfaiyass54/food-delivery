using FoodDelivery.Api.Contracts.Commerce;
using FoodDelivery.Api.Entities;

namespace FoodDelivery.Api.Services;

public interface IDeliveryManCommandService
{
    Task<ServiceResult<IReadOnlyList<DeliveryManCommandDto>>> GetAssignedCommandsAsync(
        int deliveryManId, CancellationToken ct);

    Task<ServiceResult<DeliveryDto>> SetDeliveryPriceAsync(
        int deliveryManId, int deliveryId, decimal price, CancellationToken ct);

    Task<ServiceResult<DeliveryDto>> UpdateDeliveryStatusAsync(
        int deliveryManId, int deliveryId, DeliveryStatus status, CancellationToken ct);
}
