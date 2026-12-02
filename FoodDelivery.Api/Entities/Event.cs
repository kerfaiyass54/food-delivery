using System.ComponentModel.DataAnnotations;

namespace FoodDelivery.Api.Entities;

public sealed class Event
{
    public int Id { get; set; }
    [Required, StringLength(150)] public string Name { get; set; } = string.Empty;
    public DateOnly Date { get; set; }
    public TimeOnly Hour { get; set; }
    [Required, StringLength(100)] public string Theme { get; set; } = string.Empty;
    [Required, StringLength(2000)] public string Description { get; set; } = string.Empty;

    public int RestaurantId { get; set; }
    public Restaurant Restaurant { get; set; } = null!;
    public ICollection<Ticket> Tickets { get; set; } = new List<Ticket>();
}
