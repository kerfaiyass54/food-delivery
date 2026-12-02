using System.ComponentModel.DataAnnotations;
namespace FoodDelivery.Api.Entities;
public sealed class DeliveryMan
{
 public int Id { get; set; }
 [Required, StringLength(150)] public string Name { get; set; } = string.Empty;
 [Range(typeof(decimal), "0.01", "999999.99")] public decimal Speed { get; set; }
 [Range(typeof(decimal), "0", "999999.99")] public decimal Price { get; set; }
 public bool IsAvailable { get; set; } = true;
 public ICollection<Delivery> Deliveries { get; set; } = new List<Delivery>();
}
