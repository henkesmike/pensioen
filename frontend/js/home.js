import { renderTopics } from './topics.js';
import { initManagement } from './management.js?v=beheer-regelingen-20261129';
import { initProfile } from './profile.js?v=beheer-regelingen-20261129';
import { initPlayback } from './playback.js?v=beheer-regelingen-20261129';

renderTopics();
initManagement();
initPlayback(initProfile());
