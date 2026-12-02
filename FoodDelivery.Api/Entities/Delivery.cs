using System.ComponentModel.DataAnnotations;

namespace FoodDelivery.Api.Entities;

public sealed class Delivery
{
    public int Id { get; set; }
    public DateTimeOffset Date { get; set; } = DateTimeOffset.UtcNow;
    public DeliveryStatus Status { get; set; } = DeliveryStatus.Pending;

    // A delivery belongs to the owner who created the delivery task, never to an order.
    public int? OwnerId { get; set; }
    public Owner? Owner { get; set; }

    public int DeliveryManId { get; set; }
    [Required] public DeliveryMan DeliveryMan { get; set; } = null!;
}
