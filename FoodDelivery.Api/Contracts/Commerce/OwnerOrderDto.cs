using FoodDelivery.Api.Entities;
namespace FoodDelivery.Api.Contracts.Commerce;
public sealed record OwnerOrderDto(int Id, DateTimeOffset Date, string Time, string Status, int ClientId, string ClientName, int ChefId, string ChefName, decimal TotalPrice, IReadOnlyList<OwnerOrderLineDto> Products, OwnerDeliverySummaryDto? Delivery)
{
 public static OwnerOrderDto From(FoodOrder o) => new(o.Id,o.Date,o.Time.ToString("HH:mm"),o.Status.ToString(),o.ClientId,o.Client.Name,o.ChefId,o.Chef.Name,o.Products.Sum(x => (x.Product.Price ?? 0m)*x.Quantity),o.Products.Select(x => new OwnerOrderLineDto(x.ProductId,x.Product.Name,x.Quantity,x.Product.Price ?? 0m)).ToArray(),o.Delivery is null ? null : new OwnerDeliverySummaryDto(o.Delivery.Id,o.Delivery.Status.ToString(),o.Delivery.DeliveryManId,o.Delivery.DeliveryMan.Name,o.Delivery.Date));
}
public sealed record OwnerOrderLineDto(int ProductId,string ProductName,int Quantity,decimal UnitPrice);
public sealed record OwnerDeliverySummaryDto(int Id,string Status,int DeliveryManId,string DeliveryManName,DateTimeOffset Date);
