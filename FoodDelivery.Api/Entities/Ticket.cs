using System.ComponentModel.DataAnnotations;

namespace FoodDelivery.Api.Entities;

public sealed class Ticket
{
    public int Id { get; set; }
    public DateTimeOffset DateBuy { get; set; } = DateTimeOffset.UtcNow;
    [Range(typeof(decimal), "0.01", "79228162514264337593543950335")]
    public decimal Price { get; set; }

    public int EventId { get; set; }
    public Event Event { get; set; } = null!;

    // A client is the participant. One client may buy at most one ticket per event.
    public int ClientId { get; set; }
    public Client Client { get; set; } = null!;
}
