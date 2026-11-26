// Extend the actual account/provider terminal; retain its original entrypoints.
import './b46-main';
import './b47-addon';
import './b48-addon';
import {createRoot} from 'react-dom/client';
import {navigation} from './ui/AppShell';
import {LiveStrategiesMount} from './ui/LiveStrategies';
navigation.splice(navigation.length-1,0,{path:'/live-strategies',label:'Live Strategies',icon:'strategy'});
const mount=document.createElement('div');document.body.appendChild(mount);
createRoot(mount).render(<LiveStrategiesMount/>);
