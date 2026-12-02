using System.ComponentModel.DataAnnotations;

namespace FoodDelivery.Api.Entities;

public class Delivery
{
    public int Id { get; set; }

    public DateTimeOffset Date { get; set; } = DateTimeOffset.UtcNow;

    public DeliveryStatus Status { get; set; } = DeliveryStatus.Pending;

    [Range(typeof(decimal), "0.01", "9999999999999999.99")]
    public decimal? Price { get; set; }

    // Unique FK: one order can have at most one delivery.
    public int FoodOrderId { get; set; }
    [Required] public FoodOrder FoodOrder { get; set; } = null!;

    // Required FK: every delivery is assigned to exactly one delivery man.
    public int DeliveryManId { get; set; }
    [Required] public DeliveryMan DeliveryMan { get; set; } = null!;
}
