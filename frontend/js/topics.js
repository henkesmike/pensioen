import { $ } from './dom.js';

const columns = [
  ['Gebeurtenissen', 'Wat verandert er in mijn leven?', [
    ['Overlijden', '/partnerpensioen-demo.html'], ['Arbeidsongeschikt worden'],
    ['Uit dienst gaan'], ['Met pensioen gaan'], ['Uit elkaar gaan', '/scheiden-adam.html']
  ]],
  ['Soorten pensioen', 'Wat is er geregeld?', [
    ['Ouderdomspensioen'], ['Partnerpensioen', '/partnerpensioen-demo.html'],
    ['Wezenpensioen'], ['Arbeidsongeschiktheidsvoorzieningen']
  ]],
  ['Pensioen voor', 'Voor wie is er iets geregeld?', [
    ['Mijzelf'], ['Mijn partner', '/partnerpensioen-demo.html'], ['Mijn kinderen'], ['Mijn ex-partner']
  ]]
];

export function renderTopics() {
  const container = $('columns');
  for (const [title, subtitle, items] of columns) {
    const section = document.createElement('section');
    section.className = 'column';
    const heading = document.createElement('h3');
    heading.textContent = title;
    const description = document.createElement('p');
    description.textContent = subtitle;
    section.append(heading, description);
    for (const [label, url] of items) {
      const item = document.createElement(url ? 'a' : 'button');
      item.className = 'item';
      if (url) {
        item.dataset.filmUrl = url;
      } else {
        item.disabled = true;
      }
      item.textContent = label;
      const indicator = document.createElement('span');
      indicator.textContent = url ? '›' : '·';
      item.append(indicator);
      section.append(item);
    }
    container.append(section);
  }
}
