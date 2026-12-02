using System.ComponentModel.DataAnnotations;

namespace FoodDelivery.Api.Entities;

public class FoodOrder
{
    public int Id { get; set; }
    public DateTimeOffset Date { get; set; } = DateTimeOffset.UtcNow;
    public TimeOnly Time { get; set; }

    [Range(typeof(decimal), "0", "9999999999999999.99")]
    public decimal TotalPrice { get; set; }

    public OrderStatus Status { get; set; } = OrderStatus.Pending;

    public int ClientId { get; set; }
    [Required] public Client Client { get; set; } = null!;

    // An order is currently prepared and managed by one chef.
    public int ChefId { get; set; }
    [Required] public Chef Chef { get; set; } = null!;

    public ICollection<OrderProduct> Products { get; set; } = new List<OrderProduct>();

    // A delivery is created/assigned separately; when present, it is unique to this order.
    public Delivery? Delivery { get; set; }
}
