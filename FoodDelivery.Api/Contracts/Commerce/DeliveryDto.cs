using FoodDelivery.Api.Entities;

namespace FoodDelivery.Api.Contracts.Commerce;

public sealed record DeliveryDto(
    int Id,
    DateTimeOffset Date,
    string Status,
    decimal? Price,
    int FoodOrderId,
    int DeliveryManId,
    string DeliveryManName)
{
    public static DeliveryDto From(Delivery delivery) =>
        new(delivery.Id, delivery.Date, delivery.Status.ToString(), delivery.Price,
            delivery.FoodOrderId, delivery.DeliveryManId, delivery.DeliveryMan.Name);
}
