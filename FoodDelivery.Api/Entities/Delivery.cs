using System.ComponentModel.DataAnnotations;

namespace FoodDelivery.Api.Entities;

public class Delivery
{
    public int Id { get; set; }

    public DateTimeOffset Date { get; set; } = DateTimeOffset.UtcNow;

    public DeliveryStatus Status { get; set; } = DeliveryStatus.Pending;

    // Unique FK: one order can have at most one delivery.
    public int FoodOrderId { get; set; }
    [Required] public FoodOrder FoodOrder { get; set; } = null!;

    // Required FK: every delivery is assigned to exactly one delivery man.
    public int DeliveryManId { get; set; }
    [Required] public DeliveryMan DeliveryMan { get; set; } = null!;
}
