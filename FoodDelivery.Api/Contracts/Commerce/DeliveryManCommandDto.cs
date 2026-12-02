namespace FoodDelivery.Api.Contracts.Commerce;

public sealed record DeliveryManCommandDto(
    DeliveryDto Delivery,
    OrderDto Order);
