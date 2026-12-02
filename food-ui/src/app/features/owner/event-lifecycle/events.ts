import{CommonModule,DatePipe}from'@angular/common';import{Component,inject,signal}from'@angular/core';import{FormsModule}from'@angular/forms';import{EventsService}from'../../../core/services/events.service';import{EventDto}from'../../../shared/models/event.model';
@Component({selector:'app-event-lifecycle',standalone:true,imports:[CommonModule,FormsModule,DatePipe],templateUrl:'./events.html',styleUrl:'./events.css'})
export class EventLifecycleComponent{private api=inject(EventsService);readonly events=signal<EventDto[]>([]);readonly loading=signal(true);readonly saving=signal(false);readonly error=signal('');readonly success=signal('');readonly selected=signal<EventDto|null>(null);readonly action=signal<'delay'|'cancel'|null>(null);date='';hour='18:00';reason='';
constructor(){void this.load();}
async load(){this.loading.set(true);this.error.set('');try{this.events.set(await this.api.ownerEvents());}catch{this.error.set('Events could not be loaded.');}finally{this.loading.set(false);}}
openDelay(e:EventDto){this.selected.set(e);this.action.set('delay');this.date=e.date;this.hour=e.hour.slice(0,5);this.error.set('');}
openCancel(e:EventDto){this.selected.set(e);this.action.set('cancel');this.reason='';this.error.set('');}
close(){this.action.set(null);this.selected.set(null);}
async confirm(){const e=this.selected();const action=this.action();if(!e||!action)return;if(action==='delay'&&(!this.date||!this.hour)){this.error.set('Choose a new date and time.');return;}
this.saving.set(true);this.error.set('');try{const updated=action==='delay'?await this.api.delay(e.id,this.date,this.hour.length===5?this.hour+':00':this.hour):await this.api.cancel(e.id,this.reason);this.events.update(rows=>rows.map(row=>row.id===updated.id?updated:row));this.success.set(action==='delay'?'Event schedule updated. Ticket holders can now see the new date and time.':'Event cancelled. Existing ticket records have been preserved.');this.close();}catch(err){this.error.set((err as {error?:{detail?:string;title?:string}})?.error?.detail??(err as {error?:{title?:string}})?.error?.title??'The event update failed. Refresh and retry.');}finally{this.saving.set(false);}}
}
