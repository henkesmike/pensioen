import { renderTopics } from './topics.js';
import { initManagement } from './management.js?v=regelingformulier-20261130';
import { initProfile } from './profile.js?v=regelingformulier-20261130';
import { initPlayback } from './playback.js?v=regelingformulier-20261130';

renderTopics();
initManagement();
initPlayback(initProfile());
