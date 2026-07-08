# Drive VisuAll

Pasta no Google Drive:

`VisuAll - FIAP Challenge`

Estrutura encontrada:

- `7_fotos/train/<LETRA>` e `7_fotos/test/<LETRA>`: imagens estaticas.
- `5_videos_dinamicas/H,J,K,X,Z`: videos dinamicos.
- `2_modelos_treinados`: modelos antigos.
- `3_scripts_treino`: scripts antigos do prototipo.

Recomendacao:

1. Baixe a pasta inteira pelo navegador.
2. Coloque em `drive_exports/VisuAll - FIAP Challenge`.
3. Rode o inventario:

```powershell
powershell -ExecutionPolicy Bypass -File tools\prepare_drive_dataset.ps1 -InventoryOnly
```

4. Importe landmarks para CSV:

```powershell
powershell -ExecutionPolicy Bypass -File tools\prepare_drive_dataset.ps1
```

5. Retreine:

```powershell
powershell -ExecutionPolicy Bypass -File tools\retrain_phone_models.ps1
```

Observacao: pelo Drive, a pasta dinamica `X` apareceu vazia na primeira checagem via conector. O inventario local vai confirmar depois que a pasta estiver baixada.
