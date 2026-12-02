using FoodDelivery.Api.Entities;

namespace FoodDelivery.Api.Contracts.Commerce;

public sealed record DeliveryDto(
    int Id,
    DateTimeOffset Date,
    string Status,
    int DeliveryManId,
    string DeliveryManName,
    decimal DeliveryManSpeed,
    decimal DeliveryPrice)
{
    public static DeliveryDto From(Delivery delivery) => new(
        delivery.Id,
        delivery.Date,
        delivery.Status.ToString(),
        delivery.DeliveryManId,
        delivery.DeliveryMan.Name,
        delivery.DeliveryMan.Speed,
        delivery.DeliveryMan.Price);
}
