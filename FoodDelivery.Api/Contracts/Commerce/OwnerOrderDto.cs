using FoodDelivery.Api.Entities;

namespace FoodDelivery.Api.Contracts.Commerce;

public sealed record OwnerOrderDto(
    int Id,
    DateTimeOffset Date,
    string Time,
    string Status,
    int ClientId,
    string ClientName,
    int ChefId,
    string ChefName,
    decimal TotalPrice,
    IReadOnlyList<OwnerOrderLineDto> Products,
    OwnerDeliverySummaryDto? Delivery)
{
    public static OwnerOrderDto From(FoodOrder order) => new(
        order.Id,
        order.Date,
        order.Time.ToString("HH:mm"),
        order.Status.ToString(),
        order.ClientId,
        order.Client.Name,
        order.ChefId,
        order.Chef.Name,
        order.TotalPrice,
        order.Products.Select(line => new OwnerOrderLineDto(
            line.ProductId,
            line.Product.Name,
            line.Quantity,
            line.Product.Price ?? 0m)).ToArray(),
        order.Delivery is null
            ? null
            : new OwnerDeliverySummaryDto(
                order.Delivery.Id,
                order.Delivery.Status.ToString(),
                order.Delivery.DeliveryManId,
                order.Delivery.DeliveryMan.Name,
                order.Delivery.Date));
    }
}

public sealed record OwnerOrderLineDto(int ProductId, string ProductName, int Quantity, decimal UnitPrice);

public sealed record OwnerDeliverySummaryDto(
    int Id,
    string Status,
    int DeliveryManId,
    string DeliveryManName,
    DateTimeOffset Date);
