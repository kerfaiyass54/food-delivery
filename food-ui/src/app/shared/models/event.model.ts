export interface EventDto {
 id:number; name:string; date:string; hour:string; theme:string; description:string;
 ticketPrice:number; status:'Scheduled'|'Delayed'|'Cancelled'; cancellationReason:string|null;
 restaurantId:number; restaurantName:string; ticketsSold:number; capacity:number;
}
export interface EventRequest { name:string; date:string; hour:string; theme:string; description:string; ticketPrice:number; }
export interface EventTicketDto { id:number; dateBuy:string; price:number; eventId:number; clientId:number; clientName:string; }
