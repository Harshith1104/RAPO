import {useEffect, useRef} from 'react';
import {AreaSeries, ColorType, createChart} from 'lightweight-charts';

export type NavPoint = {session: string; nav: number | null};

export function StudyNavChart({rows}: {rows: NavPoint[]}) {
  const host = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!host.current) return;
    const surface = host.current;
    const style = getComputedStyle(surface);
    const token = (name: string) => style.getPropertyValue(name).trim();
    const chart = createChart(surface, {
      autoSize: true,
      height: 190,
      layout: {
        background: {type: ColorType.Solid, color: token('--mq-surface')},
        textColor: token('--mq-muted'),
        fontSize: 11,
      },
      grid: {vertLines: {visible: false}, horzLines: {color: token('--mq-chart-grid')}},
    });
    const series = chart.addSeries(AreaSeries, {
      lineColor: token('--mq-chart-line'),
      topColor: token('--mq-chart-top'),
      bottomColor: token('--mq-chart-bottom'),
      priceLineVisible: false,
    });
    series.setData(rows.map(row => row.nav === null ? {time: row.session} : {time: row.session, value: row.nav}));
    chart.timeScale().fitContent();
    return () => chart.remove();
  }, [rows]);
  return <div className="rt-study-chart" ref={host} role="img" aria-label="Recorded end-of-session portfolio NAV in INR"/>;
}
