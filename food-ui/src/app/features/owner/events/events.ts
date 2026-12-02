import { CurrencyPipe, DatePipe, CommonModule } from '@angular/common';
import { Component, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { EventsService } from '../../../core/services/events.service';
import { EventDto, EventTicketDto } from '../../../shared/models/event.model';

@Component({ selector:'app-owner-events', standalone:true, imports:[CommonModule,FormsModule,DatePipe,CurrencyPipe],
 templateUrl:'./events.html', styleUrl:'./events.css' })
export class OwnerEventsComponent {
 private readonly api=inject(EventsService);
 readonly events=signal<EventDto[]>([]); readonly loading=signal(true); readonly error=signal('');
 readonly query=signal(''); readonly status=signal(''); readonly selected=signal<EventDto|null>(null);
 readonly tickets=signal<EventTicketDto[]>([]); readonly ticketsLoading=signal(false);
 readonly visible=computed(()=>this.events().filter(e=>
  (!this.status()||e.status===this.status()) &&
  (!this.query()||[e.name,e.theme,e.description].some(v=>v.toLowerCase().includes(this.query().toLowerCase())))));
 readonly upcoming=computed(()=>this.events().filter(e=>e.status!=='Cancelled'&&e.date>=new Date().toISOString().slice(0,10)).length);
 readonly sold=computed(()=>this.events().reduce((n,e)=>n+e.ticketsSold,0));
 constructor(){void this.load();}
 async load():Promise<void>{this.loading.set(true);this.error.set('');try{this.events.set(await this.api.ownerEvents());}catch{this.error.set('Events could not be loaded. Check the API connection and retry.');}finally{this.loading.set(false);}}
 async inspect(event:EventDto):Promise<void>{this.selected.set(event);this.ticketsLoading.set(true);try{this.tickets.set(await this.api.tickets(event.id));}catch{this.error.set('Ticket details could not be loaded.');this.tickets.set([]);}finally{this.ticketsLoading.set(false);}}
 close():void{this.selected.set(null);this.tickets.set([]);}
}
