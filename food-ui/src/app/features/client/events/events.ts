import{CommonModule,CurrencyPipe,DatePipe}from'@angular/common';import{Component,computed,inject,signal}from'@angular/core';import{FormsModule}from'@angular/forms';import{EventsService}from'../../../core/services/events.service';import{EventDto}from'../../../shared/models/event.model';
@Component({selector:'app-client-events',standalone:true,imports:[CommonModule,FormsModule,CurrencyPipe,DatePipe],templateUrl:'./events.html',styleUrl:'./events.css'})
export class ClientEventsComponent{private api=inject(EventsService);readonly events=signal<EventDto[]>([]);readonly loading=signal(true);readonly error=signal('');readonly query=signal('');readonly theme=signal('');readonly selected=signal<EventDto|null>(null);
readonly themes=computed(()=>Array.from(new Set(this.events().map(e=>e.theme))).sort());
readonly visible=computed(()=>this.events().filter(e=>(!this.query()||[e.name,e.theme,e.restaurantName,e.description].some(v=>v.toLowerCase().includes(this.query().toLowerCase())))&&(!this.theme()||e.theme===this.theme())));
readonly upcoming=computed(()=>this.events().filter(e=>e.date>=new Date().toISOString().slice(0,10)&&e.status!=='Cancelled').length);
constructor(){void this.load();}
async load(){this.loading.set(true);this.error.set('');try{this.events.set(await this.api.browse());}catch{this.error.set('Events could not be loaded. Please try again.');}finally{this.loading.set(false);}}
open(e:EventDto){this.selected.set(e);}close(){this.selected.set(null);}
}
