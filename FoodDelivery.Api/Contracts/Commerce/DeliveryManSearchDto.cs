namespace FoodDelivery.Api.Contracts.Commerce;
public sealed record DeliveryManSearchDto(int Id,string Name,decimal Speed,decimal Price,bool IsAvailable,int ActiveDeliveries);
