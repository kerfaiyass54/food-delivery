import{CommonModule,CurrencyPipe,DatePipe}from'@angular/common';import{Component,computed,inject,signal}from'@angular/core';import{FormsModule}from'@angular/forms';import{EventsService}from'../../../core/services/events.service';import{EventDto,EventTicketDto}from'../../../shared/models/event.model';
@Component({selector:'app-event-tickets',standalone:true,imports:[CommonModule,FormsModule,CurrencyPipe,DatePipe],templateUrl:'./events.html',styleUrl:'./events.css'})
export class EventTicketsComponent{private api=inject(EventsService);readonly events=signal<EventDto[]>([]);readonly selectedId=signal<number|null>(null);readonly tickets=signal<EventTicketDto[]>([]);readonly loading=signal(true);readonly ticketLoading=signal(false);readonly error=signal('');readonly query=signal('');
readonly selected=computed(()=>this.events().find(e=>e.id===this.selectedId())??null);
readonly remaining=computed(()=>Math.max(0,(this.selected()?.capacity??0)-(this.selected()?.ticketsSold??0)));
readonly visibleTickets=computed(()=>this.tickets().filter(t=>!this.query()||t.clientName.toLowerCase().includes(this.query().toLowerCase())||String(t.id).includes(this.query())));
constructor(){void this.load();}
async load(){this.loading.set(true);this.error.set('');try{this.events.set(await this.api.ownerEvents());if(this.events().length&&!this.selectedId())await this.select(this.events()[0].id);}catch{this.error.set('Could not load event ticket data.');}finally{this.loading.set(false);}}
async select(id:number){this.selectedId.set(id);this.ticketLoading.set(true);this.error.set('');try{this.tickets.set(await this.api.tickets(id));}catch{this.error.set('Ticket records could not be loaded.');this.tickets.set([]);}finally{this.ticketLoading.set(false);}}
}
