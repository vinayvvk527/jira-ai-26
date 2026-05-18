import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';
import { Breakdown, BreakdownRequest } from '../models/work-item.model';

@Injectable({ providedIn: 'root' })
export class BreakdownService {
  private http = inject(HttpClient);
  // In dev nginx proxies /api to the backend container; locally Angular
  // dev-server also proxies via proxy.conf.json.
  private base = '/api';

  generate(req: BreakdownRequest): Observable<Breakdown> {
    return this.http.post<Breakdown>(`${this.base}/breakdown`, req);
  }
}
