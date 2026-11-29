import { renderTopics } from './topics.js';
import { initManagement } from './management.js';
import { initProfile } from './profile.js?v=personages-20261129';
import { initPlayback } from './playback.js?v=personages-20261129';

renderTopics();
initManagement();
initPlayback(initProfile());
