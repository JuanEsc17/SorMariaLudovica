document.addEventListener("DOMContentLoaded", function () {
    const tipoPersonalSelect = document.getElementById("tipo_personal_id");
    const sectorSelect = document.getElementById("sector_id");

    function controlarEstadoSector() {
        if (!tipoPersonalSelect || !sectorSelect) return;

        const selectedOption = tipoPersonalSelect.options[tipoPersonalSelect.selectedIndex];
        const textoTipo = selectedOption ? selectedOption.text.toLowerCase() : "";

        if (textoTipo.includes("residente")) {
            sectorSelect.value = "";
            sectorSelect.disabled = true;
            sectorSelect.style.backgroundColor = "#e9ecef";
        } else {
            sectorSelect.disabled = false;
            sectorSelect.style.backgroundColor = "";
        }
    }

    controlarEstadoSector();
    tipoPersonalSelect.addEventListener("change", controlarEstadoSector);
});