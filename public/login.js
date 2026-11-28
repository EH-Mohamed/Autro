document.querySelector('form').addEventListener('submit', (event) => {
  event.preventDefault();
  const name = new FormData(event.currentTarget).get('name').trim();
  sessionStorage.setItem('autro-guest', JSON.stringify({
    id: crypto.randomUUID(),
    name: name || `زائر ${crypto.getRandomValues(new Uint16Array(1))[0] % 900 + 100}`,
  }));
  location.assign('/chat');
});
