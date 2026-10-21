// JavaScript propio, sin librerías. Maneja el menú móvil, los menús desplegables y los avisos.
//
//   data-menu-toggle="<id>"      botón que muestra/oculta el elemento con ese id (menú móvil)
//   data-dropdown-toggle="<id>"  botón que abre/cierra el panel [data-dropdown-panel] con ese id
//   data-dismiss                 botón que cierra (elimina) su aviso [role="alert"]

document.addEventListener('click', (evento) => {
  const menu = evento.target.closest('[data-menu-toggle]');
  if (menu) {
    document.getElementById(menu.dataset.menuToggle).classList.toggle('hidden');
    return;
  }

  const cerrar = evento.target.closest('[data-dismiss]');
  if (cerrar) {
    cerrar.closest('[role="alert"]').remove();
    return;
  }

  // Un clic en cualquier otro lugar cierra los desplegables; si fue en su botón, alterna ese.
  const boton = evento.target.closest('[data-dropdown-toggle]');
  document.querySelectorAll('[data-dropdown-panel]').forEach((panel) => {
    if (boton && panel.id === boton.dataset.dropdownToggle) {
      panel.classList.toggle('hidden');
    } else {
      panel.classList.add('hidden');
    }
  });
});

document.addEventListener('keydown', (evento) => {
  if (evento.key === 'Escape') {
    document.querySelectorAll('[data-dropdown-panel]').forEach((p) => p.classList.add('hidden'));
  }
});
