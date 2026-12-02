import{CommonModule,CurrencyPipe,DatePipe}from'@angular/common';import{Component,inject,signal}from'@angular/core';import{FormsModule}from'@angular/forms';import{EventsService}from'../../../core/services/events.service';import{EventDto,EventRequest}from'../../../shared/models/event.model';
@Component({selector:'app-organize-events',standalone:true,imports:[CommonModule,FormsModule,CurrencyPipe,DatePipe],templateUrl:'./events.html',styleUrl:'./events.css'})
export class OrganizeEventsComponent{private api=inject(EventsService);readonly minDate=new Date().toISOString().slice(0,10);readonly events=signal<EventDto[]>([]);readonly loading=signal(true);readonly saving=signal(false);readonly error=signal('');readonly success=signal('');readonly editing=signal<number|null>(null);readonly formOpen=signal(false);
name='';date='';hour='18:00';theme='';description='';ticketPrice=25;
constructor(){void this.load();}
async load(){this.loading.set(true);try{this.events.set(await this.api.ownerEvents());}catch{this.error.set('Unable to load events. Retry after checking the API.');}finally{this.loading.set(false);}}
openCreate(){this.reset();this.formOpen.set(true);}
openEdit(e:EventDto){this.editing.set(e.id);this.name=e.name;this.date=e.date;this.hour=e.hour.slice(0,5);this.theme=e.theme;this.description=e.description;this.ticketPrice=e.ticketPrice;this.formOpen.set(true);this.error.set('');}
reset(){this.editing.set(null);this.name='';this.date='';this.hour='18:00';this.theme='';this.description='';this.ticketPrice=25;this.error.set('');}
close(){this.formOpen.set(false);this.reset();}
async save(){if(!this.name.trim()||!this.date||!this.hour||!this.theme.trim()||!this.description.trim()||this.ticketPrice<=0){this.error.set('Complete every required field and enter a ticket price greater than zero.');return;}
const request:EventRequest={name:this.name.trim(),date:this.date,hour:this.hour.length===5?this.hour+':00':this.hour,theme:this.theme.trim(),description:this.description.trim(),ticketPrice:Number(this.ticketPrice)};
this.saving.set(true);this.error.set('');this.success.set('');
try{const id=this.editing();const saved=id?await this.api.update(id,request):await this.api.create(request);this.events.update(rows=>id?rows.map(e=>e.id===id?saved:e):[saved,...rows]);this.success.set(id?'Event updated successfully.':'Event created successfully.');this.close();}
catch(e){this.error.set((e as {error?:{detail?:string;title?:string}})?.error?.detail??(e as {error?:{title?:string}})?.error?.title??'The event could not be saved. Check your details and retry.');}
finally{this.saving.set(false);}}
}
