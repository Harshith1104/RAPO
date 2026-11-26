// Additive composition: all sealed B4.3/B4.5 sources remain byte-identical.
import './main';
import {createRoot} from 'react-dom/client';
import {CoverageMount} from './ui/CoverageResearch';
const mount=document.createElement('div');document.body.appendChild(mount);
createRoot(mount).render(<CoverageMount/>);
