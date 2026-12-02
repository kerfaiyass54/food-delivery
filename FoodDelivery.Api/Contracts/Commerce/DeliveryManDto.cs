using FoodDelivery.Api.Entities;

namespace FoodDelivery.Api.Contracts.Commerce;

public sealed record DeliveryManDto(int Id, string Name, decimal Speed, decimal Price)
{
    public static DeliveryManDto From(DeliveryMan deliveryMan) =>
        new(deliveryMan.Id, deliveryMan.Name, deliveryMan.Speed, deliveryMan.Price);
}
