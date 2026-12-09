# Cómo aplicar el paquete del 8 dic en el notebook

El zip trae **solo archivos nuevos o modificados**, con sus rutas relativas a la raíz del repo. Modifica 4 archivos
existentes (`src/occs/profile.py`, `src/occs/capture/absorber_rate.py`, `proyecto_h2/ESTADO.md`,
`agents/agente_hidrogeno.md`); el resto es nuevo. No borra nada.

```bash
# 1. Repo al día (primera vez: git clone https://github.com/vicentecarrillozamorano-dev/OCCS.git)
cd OCCS
git switch main
git pull
git status                       # debe estar limpio

# 2. Descomprimir el zip EN LA RAÍZ del repo (aceptar reemplazar los 4 archivos)
#    Windows: clic derecho > Extraer todo > elegir la carpeta OCCS
#    Git Bash: unzip -o ~/Downloads/parche_H2_entrega_8dic.zip -d .

# 3. Revisar qué cambió (solo deben aparecer esos 4 archivos con pocas líneas)
git status
git diff --stat

# 4. Entorno y verificación (~5 min)
python -m venv .venv
.venv\Scripts\activate           # Git Bash: source .venv/Scripts/activate
pip install -e ".[dev]"
python -m pytest tests/test_enhancement_mcft.py -q        # 19 passed
python proyecto_h2/scripts/caso_nuevo_parche.py --solo-figuras   # regenera figuras y tablas desde el JSON

# 5. Dos commits separados, para que la modificación sea fácil de identificar (criterio 7)
git add src/occs/transport/enhancement_mcft.py src/occs/profile.py src/occs/capture/absorber_rate.py tests/test_enhancement_mcft.py docs/parche_H2.md
git commit -F proyecto_h2/entrega_final/msg_commit_1.txt
git add proyecto_h2/ agents/agente_hidrogeno.md
git commit -F proyecto_h2/entrega_final/msg_commit_2.txt
git push

# 6. Comprobar que el parche se ve aislado respecto del código del profesor
git fetch --tags
git diff --stat occs-v0.8-huerta -- src/
```

Si `occs-v0.8-huerta` no aparece en el notebook, el tag no alcanzó a subir desde el PC. Créalo ahí:
```bash
git remote add upstream https://github.com/fdt-uc-chile/occs.git
git remote set-url --push upstream no_push
git fetch upstream
git tag -a occs-v0.8-huerta b5c8d86 -m "Ultimo commit de occs (F. Huerta) antes de las modificaciones de V. Carrillo"
git push origin occs-v0.8-huerta
```

**Al final (mañana, antes de las 17:30):**
```bash
git tag -a entrega-H2-2026-12-09 -m "Entrega final IIQ3843"
git push origin main --tags
```
Enlace para Canvas: `https://github.com/vicentecarrillozamorano-dev/OCCS/tree/entrega-H2-2026-12-09`
(el repo debe ser público o el profesor debe tener acceso).
