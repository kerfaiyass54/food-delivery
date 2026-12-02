import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { firstValueFrom } from 'rxjs';
import { ApiConfigService } from '../api-config.service';
import { EventDto, EventRequest, EventTicketDto } from '../../../shared/models/event.model';

@Injectable({ providedIn:'root' })
export class EventsService {
 private readonly http=inject(HttpClient);
 private readonly config=inject(ApiConfigService);
 async browse():Promise<EventDto[]> { const c=await this.config.get(); return firstValueFrom(this.http.get<EventDto[]>(`${c.apiBaseUrl}/events`)); }
 async ownerEvents():Promise<EventDto[]> { const c=await this.config.get(); return firstValueFrom(this.http.get<EventDto[]>(`${c.apiBaseUrl}/owners/${c.ownerId}/events`)); }
 async create(request:EventRequest):Promise<EventDto> { const c=await this.config.get(); return firstValueFrom(this.http.post<EventDto>(`${c.apiBaseUrl}/owners/${c.ownerId}/events`,request)); }
 async update(id:number,request:EventRequest):Promise<EventDto> { const c=await this.config.get(); return firstValueFrom(this.http.put<EventDto>(`${c.apiBaseUrl}/owners/${c.ownerId}/events/${id}`,request)); }
 async delay(id:number,date:string,hour:string):Promise<EventDto> { const c=await this.config.get(); return firstValueFrom(this.http.post<EventDto>(`${c.apiBaseUrl}/owners/${c.ownerId}/events/${id}/delay`,{date,hour})); }
 async cancel(id:number,reason:string):Promise<EventDto> { const c=await this.config.get(); return firstValueFrom(this.http.post<EventDto>(`${c.apiBaseUrl}/owners/${c.ownerId}/events/${id}/cancel`,{reason})); }
 async tickets(id:number):Promise<EventTicketDto[]> { const c=await this.config.get(); return firstValueFrom(this.http.get<EventTicketDto[]>(`${c.apiBaseUrl}/owners/${c.ownerId}/events/${id}/tickets`)); }
 async buyTicket(clientId:number,eventId:number):Promise<EventTicketDto> { const c=await this.config.get(); return firstValueFrom(this.http.post<EventTicketDto>(`${c.apiBaseUrl}/clients/${clientId}/events/${eventId}/tickets`,{})); }
 async clientTickets(clientId:number):Promise<EventTicketDto[]> { const c=await this.config.get(); return firstValueFrom(this.http.get<EventTicketDto[]>(`${c.apiBaseUrl}/clients/${clientId}/tickets`)); }
}
