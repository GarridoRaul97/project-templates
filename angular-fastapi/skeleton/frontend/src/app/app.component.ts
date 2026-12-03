import { CommonModule } from '@angular/common';
import { HttpClient } from '@angular/common/http';
import { Component, OnInit, inject } from '@angular/core';

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [CommonModule],
  template: `
    <main class="mx-auto flex min-h-screen max-w-3xl flex-col justify-center gap-6 p-8">
      <p class="text-sm uppercase tracking-[0.3em] text-red-400"Proyecto</p>
      <h1 class="text-3xl font-semibold">{{ title }}</h1>
      <p class="text-slate-400">Angular + FastAPI + PostgreSQL, listo para crecer.</p>
      <div class="rounded-2xl border border-white/10 bg-white/[0.04] p-6">
        <p class="text-sm text-slate-400">Estado del servicio</p>
        <p class="mt-2 text-2xl font-semibold" [class.text-emerald-300]="status === 'ok'" [class.text-amber-300]="status !== 'ok'">
          {{ status }}
        </p>
        <p class="mt-1 text-xs text-slate-500">Base de datos: {{ database }}</p>
      </div>
    </main>
  `,
})
export class AppComponent implements OnInit {
  private readonly http = inject(HttpClient);
  readonly title = 'Example App';
  status = 'cargando';
  database = '…';

  ngOnInit(): void {
    this.http.get<{ status: string; database: string }>('/api/health').subscribe({
      next: data => {
        this.status = data.status;
        this.database = data.database;
      },
      error: () => (this.status = 'sin conexión'),
    });
  }
}
