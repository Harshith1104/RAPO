// Additive composition:the sealed five-view app and its API stay byte-identical.
import './strategy-demo-main';
import {createRoot} from 'react-dom/client';
import {HMMContributionMount} from './ui/HMMContribution';
const mount=document.createElement('div');document.body.appendChild(mount);
createRoot(mount).render(<HMMContributionMount/>);
