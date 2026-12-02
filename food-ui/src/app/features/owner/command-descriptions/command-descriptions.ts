import { CommonModule } from '@angular/common';
import { Component, inject, signal } from '@angular/core';
import { CommandDescription, CommandDescriptionsService } from '../../../core/services/commerce/command-descriptions.service';
import { ApiConfigService } from '../../../core/services/api-config.service';

@Component({
  selector: 'app-owner-command-descriptions',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './command-descriptions.html',
  styleUrl: './command-descriptions.css',
})
export class OwnerCommandDescriptionsComponent {
  private readonly api = inject(CommandDescriptionsService);
  private readonly config = inject(ApiConfigService);
  readonly items = signal<CommandDescription[]>([]);
  readonly loading = signal(true);
  readonly error = signal('');

  constructor() { void this.load(); }

  async load(): Promise<void> {
    this.loading.set(true);
    this.error.set('');
    try {
      const { ownerId } = await this.config.get();
      this.items.set(await this.api.getForOwner(ownerId));
    } catch {
      this.error.set('Could not load command descriptions. Check that the Python service and MongoDB are running.');
    } finally {
      this.loading.set(false);
    }
  }
}