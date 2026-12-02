using FoodDelivery.Api.Contracts.Commerce;
namespace FoodDelivery.Api.Services;
public interface IDeliveryAssignmentService { Task<ServiceResult<OwnerOrderDto>> AssignAsync(int ownerId,int orderId,int deliveryManId,CancellationToken ct); }
