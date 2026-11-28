const query = new URLSearchParams(location.search);

if (query.get('beheer') === 'regelingen') {
  if (sessionStorage.getItem('regelingbeheer-toegang') !== 'ja') {
    location.replace('/');
  } else {
    sessionStorage.removeItem('regelingbeheer-toegang');
    document.documentElement.classList.add('management-mode');
  }
}

if (query.get('onderwerp') === 'scheiden') {
  location.replace('/scheiden-adam.html');
}
