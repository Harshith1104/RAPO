import {readApiResponse} from './api';
import type {ChartBar} from './TradingChart';

export type History = {records: ChartBar[]; source_name: string};

export async function rapoGet<T>(path: string, signal?: AbortSignal): Promise<T> {
  return readApiResponse<T>(await fetch('/api/rapo' + path, {signal}));
}
