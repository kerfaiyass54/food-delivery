using Microsoft.AspNetCore.Authorization;
using System.Data;
using FoodDelivery.Api.Contracts.Events;
using FoodDelivery.Api.Data;
using FoodDelivery.Api.Entities;
using FoodDelivery.Api.Security;
using Microsoft.AspNetCore.Mvc;
using Microsoft.EntityFrameworkCore;

namespace FoodDelivery.Api.Controllers;

[ApiController]
[Authorize]
public sealed class EventsController : ControllerBase
{
 private readonly FoodDeliveryDbContext _db;
 private readonly ILogger<EventsController> _logger;
 public EventsController(FoodDeliveryDbContext db, ILogger<EventsController> logger) { _db = db; _logger = logger; }

 [HttpGet("api/events")]
 public async Task<ActionResult<IReadOnlyList<EventDto>>> Browse(CancellationToken ct)
 {
  var rows = await _db.Events.AsNoTracking().Include(x => x.Restaurant).Include(x => x.Tickets)
   .OrderBy(x => x.Date).ThenBy(x => x.Hour).ToListAsync(ct);
  return Ok(rows.Select(ToDto).ToList());
 }

 [HttpGet("api/events/{eventId:int}")]
 public async Task<ActionResult<EventDto>> GetById(int eventId, CancellationToken ct)
 {
  var item = await _db.Events.AsNoTracking().Include(x => x.Restaurant).Include(x => x.Tickets)
   .SingleOrDefaultAsync(x => x.Id == eventId, ct);
  return item is null ? NotFound(new ProblemDetails { Title = "Event not found" }) : Ok(ToDto(item));
 }

 [Authorize(Policy = "OwnerOnly")]
 [HttpGet("api/owners/{ownerId:int}/events")]
 public async Task<ActionResult<IReadOnlyList<EventDto>>> OwnerEvents(int ownerId, CancellationToken ct)
 {
  if (!User.CanAccessResource("owner_id", ownerId)) return Forbid();
  var restaurant = await _db.Restaurants.AsNoTracking().SingleOrDefaultAsync(x => x.OwnerId == ownerId, ct);
  if (restaurant is null) return NotFound(new ProblemDetails { Title = "Restaurant not found" });
  var rows = await _db.Events.AsNoTracking().Where(x => x.RestaurantId == restaurant.Id)
   .Include(x => x.Restaurant).Include(x => x.Tickets).OrderBy(x => x.Date).ThenBy(x => x.Hour).ToListAsync(ct);
  return Ok(rows.Select(ToDto).ToList());
 }

 [Authorize(Policy = "OwnerOnly")]
 [HttpPost("api/owners/{ownerId:int}/events")]
 public async Task<ActionResult<EventDto>> Create(int ownerId, [FromBody] EventRequest request, CancellationToken ct)
 {
  if (!User.CanAccessResource("owner_id", ownerId)) return Forbid();
  var restaurant = await _db.Restaurants.SingleOrDefaultAsync(x => x.OwnerId == ownerId, ct);
  if (restaurant is null) return NotFound(new ProblemDetails { Title = "Restaurant not found" });
  if (request.Date < DateOnly.FromDateTime(DateTime.UtcNow))
   return BadRequest(new ProblemDetails { Title = "Invalid event date", Detail = "Choose today or a future date." });
  var item = new Event { Name = request.Name.Trim(), Date = request.Date, Hour = request.Hour,
   Theme = request.Theme.Trim(), Description = request.Description.Trim(), TicketPrice = request.TicketPrice, RestaurantId = restaurant.Id };
  _db.Events.Add(item); await _db.SaveChangesAsync(ct);
  item.Restaurant = restaurant; item.Tickets = new List<Ticket>();
  _logger.LogInformation("Owner {OwnerId} created event {EventId}", ownerId, item.Id);
  return Created($"/api/events/{item.Id}", ToDto(item));
 }

 [Authorize(Policy = "OwnerOnly")]
 [HttpPut("api/owners/{ownerId:int}/events/{eventId:int}")]
 public async Task<ActionResult<EventDto>> Update(int ownerId, int eventId, [FromBody] EventRequest request, CancellationToken ct)
 {
  if (!User.CanAccessResource("owner_id", ownerId)) return Forbid();
  var item = await FindOwned(ownerId, eventId, ct);
  if (item is null) return NotFound(new ProblemDetails { Title = "Event not found" });
  if (item.Status == "Cancelled") return Conflict(new ProblemDetails { Title = "Cancelled events cannot be edited." });
  if (request.Date < DateOnly.FromDateTime(DateTime.UtcNow)) return BadRequest(new ProblemDetails { Title = "Choose today or a future date." });
  item.Name = request.Name.Trim(); item.Date = request.Date; item.Hour = request.Hour;
  item.Theme = request.Theme.Trim(); item.Description = request.Description.Trim(); item.TicketPrice = request.TicketPrice;
  await _db.SaveChangesAsync(ct); return Ok(ToDto(item));
 }

 [Authorize(Policy = "OwnerOnly")]
 [HttpPost("api/owners/{ownerId:int}/events/{eventId:int}/delay")]
 public async Task<ActionResult<EventDto>> Delay(int ownerId, int eventId, [FromBody] DelayEventRequest request, CancellationToken ct)
 {
  if (!User.CanAccessResource("owner_id", ownerId)) return Forbid();
  var item = await FindOwned(ownerId, eventId, ct);
  if (item is null) return NotFound(new ProblemDetails { Title = "Event not found" });
  if (item.Status == "Cancelled") return Conflict(new ProblemDetails { Title = "A cancelled event cannot be rescheduled." });
  if (request.Date < DateOnly.FromDateTime(DateTime.UtcNow)) return BadRequest(new ProblemDetails { Title = "The new date must be today or later." });
  item.Date = request.Date; item.Hour = request.Hour; item.Status = "Delayed";
  await _db.SaveChangesAsync(ct); return Ok(ToDto(item));
 }

 [Authorize(Policy = "OwnerOnly")]
 [HttpPost("api/owners/{ownerId:int}/events/{eventId:int}/cancel")]
 public async Task<ActionResult<EventDto>> Cancel(int ownerId, int eventId, [FromBody] CancelEventRequest request, CancellationToken ct)
 {
  if (!User.CanAccessResource("owner_id", ownerId)) return Forbid();
  var item = await FindOwned(ownerId, eventId, ct);
  if (item is null) return NotFound(new ProblemDetails { Title = "Event not found" });
  if (item.Status == "Cancelled") return Conflict(new ProblemDetails { Title = "Event is already cancelled." });
  item.Status = "Cancelled"; item.CancellationReason = string.IsNullOrWhiteSpace(request.Reason) ? null : request.Reason.Trim();
  await _db.SaveChangesAsync(ct); return Ok(ToDto(item));
 }

 [Authorize(Policy = "OwnerOnly")]
 [HttpGet("api/owners/{ownerId:int}/events/{eventId:int}/tickets")]
 public async Task<ActionResult<IReadOnlyList<EventTicketDto>>> EventTickets(int ownerId, int eventId, CancellationToken ct)
 {
  if (!User.CanAccessResource("owner_id", ownerId)) return Forbid();
  if (!await _db.Events.AnyAsync(x => x.Id == eventId && x.Restaurant.OwnerId == ownerId, ct))
   return NotFound(new ProblemDetails { Title = "Event not found" });
  var rows = await _db.Tickets.AsNoTracking().Where(x => x.EventId == eventId).OrderByDescending(x => x.DateBuy)
   .Select(x => new EventTicketDto(x.Id, x.DateBuy, x.Price, x.EventId, x.ClientId, x.Client.Name)).ToListAsync(ct);
  return Ok(rows);
 }

 [Authorize(Policy = "ClientOnly")]
 [HttpPost("api/clients/{clientId:int}/events/{eventId:int}/tickets")]
 public async Task<ActionResult<EventTicketDto>> BuyTicket(int clientId, int eventId, CancellationToken ct)
 {
  if (!User.CanAccessResource("client_id", clientId)) return Forbid();
  await using var tx = await _db.Database.BeginTransactionAsync(IsolationLevel.Serializable, ct);
  if (!await _db.Clients.AnyAsync(x => x.Id == clientId, ct)) return NotFound(new ProblemDetails { Title = "Client not found" });
  var item = await _db.Events.Include(x => x.Restaurant).SingleOrDefaultAsync(x => x.Id == eventId, ct);
  if (item is null) return NotFound(new ProblemDetails { Title = "Event not found" });
  if (item.Status == "Cancelled" || item.Date < DateOnly.FromDateTime(DateTime.UtcNow))
   return Conflict(new ProblemDetails { Title = "This event is not available for ticket purchases." });
  if (await _db.Tickets.AnyAsync(x => x.EventId == eventId && x.ClientId == clientId, ct))
   return Conflict(new ProblemDetails { Title = "You already have a ticket for this event." });
  if (await _db.Tickets.CountAsync(x => x.EventId == eventId, ct) >= item.Restaurant.Capacity)
   return Conflict(new ProblemDetails { Title = "This event has reached the restaurant capacity." });
  var ticket = new Ticket { EventId = eventId, ClientId = clientId, Price = item.TicketPrice, DateBuy = DateTimeOffset.UtcNow };
  _db.Tickets.Add(ticket);
  try { await _db.SaveChangesAsync(ct); await tx.CommitAsync(ct); }
  catch (DbUpdateException) { await tx.RollbackAsync(ct); return Conflict(new ProblemDetails { Title = "Ticket purchase conflict", Detail = "Refresh the event and try again." }); }
  var clientName = await _db.Clients.Where(x => x.Id == clientId).Select(x => x.Name).SingleAsync(ct);
  return Created($"/api/clients/{clientId}/tickets/{ticket.Id}", new EventTicketDto(ticket.Id, ticket.DateBuy, ticket.Price, ticket.EventId, ticket.ClientId, clientName));
 }

 [Authorize(Policy = "ClientOnly")]
 [HttpGet("api/clients/{clientId:int}/tickets")]
 public async Task<ActionResult<IReadOnlyList<EventTicketDto>>> ClientTickets(int clientId, CancellationToken ct)
 {
  if (!User.CanAccessResource("client_id", clientId)) return Forbid();
  if (!await _db.Clients.AnyAsync(x => x.Id == clientId, ct)) return NotFound(new ProblemDetails { Title = "Client not found" });
  var rows = await _db.Tickets.AsNoTracking().Where(x => x.ClientId == clientId).OrderByDescending(x => x.DateBuy)
   .Select(x => new EventTicketDto(x.Id, x.DateBuy, x.Price, x.EventId, x.ClientId, x.Client.Name)).ToListAsync(ct);
  return Ok(rows);
 }

 private Task<Event?> FindOwned(int ownerId, int eventId, CancellationToken ct) =>
  _db.Events.Include(x => x.Restaurant).Include(x => x.Tickets)
   .SingleOrDefaultAsync(x => x.Id == eventId && x.Restaurant.OwnerId == ownerId, ct);

 private static EventDto ToDto(Event x) => new(x.Id, x.Name, x.Date, x.Hour, x.Theme, x.Description,
  x.TicketPrice, x.Status, x.CancellationReason, x.RestaurantId, x.Restaurant.Name, x.Tickets.Count, x.Restaurant.Capacity);
}
