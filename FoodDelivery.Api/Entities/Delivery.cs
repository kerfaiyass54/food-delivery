using System.ComponentModel.DataAnnotations;
namespace FoodDelivery.Api.Entities;
public sealed class Delivery
{
 public int Id { get; set; }
 public DateTimeOffset Date { get; set; } = DateTimeOffset.UtcNow;
 public DeliveryStatus Status { get; set; } = DeliveryStatus.Pending;
 public int OrderId { get; set; }
 [Required] public FoodOrder Order { get; set; } = null!;
 public int DeliveryManId { get; set; }
 [Required] public DeliveryMan DeliveryMan { get; set; } = null!;
}
