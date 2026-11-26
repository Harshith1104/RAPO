// Reuse the actual QuantLab workspace and its original research additions.
import './b46-main';
import './b47-addon';
import './b48-addon';
import {createRoot} from 'react-dom/client';
import {navigation} from './ui/AppShell';
import {CurrentMarkowitzMount} from './ui/CurrentMarkowitz';
navigation.splice(navigation.length-1,0,{path:'/live-strategies',label:'Live Strategies',icon:'strategy'});
const host=document.createElement('div');document.body.appendChild(host);
createRoot(host).render(<CurrentMarkowitzMount/>);
