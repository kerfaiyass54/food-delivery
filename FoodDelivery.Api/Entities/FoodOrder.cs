using System.ComponentModel.DataAnnotations;

namespace FoodDelivery.Api.Entities;

public class FoodOrder
{
    public int Id { get; set; }
    public DateTimeOffset Date { get; set; } = DateTimeOffset.UtcNow;
    public TimeOnly Time { get; set; }
    public OrderStatus Status { get; set; } = OrderStatus.Pending;
    public int ClientId { get; set; }
    [Required] public Client Client { get; set; } = null!;
    public ICollection<OrderProduct> Products { get; set; } = new List<OrderProduct>();

    // The total is derived from the requested product lines, not stored separately.
    public decimal TotalPrice => Products.Sum(line => (line.Product.Price ?? 0m) * line.Quantity);
}
