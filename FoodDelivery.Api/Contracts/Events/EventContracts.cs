using System.ComponentModel.DataAnnotations;
namespace FoodDelivery.Api.Contracts.Events;
public sealed record EventRequest(
 [property: Required, StringLength(150)] string Name, DateOnly Date, TimeOnly Hour,
 [property: Required, StringLength(100)] string Theme,
 [property: Required, StringLength(2000)] string Description,
 [property: Range(typeof(decimal), "0.01", "1000000")] decimal TicketPrice);
public sealed record DelayEventRequest(DateOnly Date, TimeOnly Hour);
public sealed record CancelEventRequest([property: StringLength(500)] string? Reason);
public sealed record EventDto(int Id, string Name, DateOnly Date, TimeOnly Hour, string Theme, string Description,
 decimal TicketPrice, string Status, string? CancellationReason, int RestaurantId, string RestaurantName, int TicketsSold, int Capacity);
public sealed record EventTicketDto(int Id, DateTimeOffset DateBuy, decimal Price, int EventId, int ClientId, string ClientName);
