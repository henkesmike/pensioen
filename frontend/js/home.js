import { renderTopics } from './topics.js';
import { initManagement } from './management.js';
import { initProfile } from './profile.js';
import { initPlayback } from './playback.js';

renderTopics();
initManagement();
initPlayback(initProfile());
