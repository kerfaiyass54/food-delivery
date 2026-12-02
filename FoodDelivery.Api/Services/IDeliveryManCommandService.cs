using FoodDelivery.Api.Contracts.Commerce;

namespace FoodDelivery.Api.Services;

public interface IDeliveryManCommandService
{
    Task<ServiceResult<IReadOnlyList<DeliveryManCommandDto>>> GetAssignedCommandsAsync(
        int deliveryManId, CancellationToken ct);
}
