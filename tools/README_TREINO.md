# Treino VisuAll V2

Fluxo curto:

1. No app, abra `CALIBRAR`.
2. Grave e salve letras, principalmente as que erram mais.
3. Rode `tools\full_training_cycle.ps1` no PC.
5. Os modelos novos saem em `model_exports/phone_retrain_*`.

Meta de amostras:

- `24` por letra = basico para testar o caminho.
- `96` por letra = forte para comecar a esperar melhora real.
- Para letras problemáticas, faca mais de uma rodada: `E`, `I`, `U`, `J`, `X`.

Esse comando unico faz:

- puxa os CSVs do celular;
- gera o resumo das letras treinadas;
- retreina os modelos;
- confere se os `.onnx` gerados abrem corretamente.
- cria um diagnostico dizendo se vale aplicar o modelo.

Comando:

```powershell
powershell -ExecutionPolicy Bypass -File tools\full_training_cycle.ps1
```

Se quiser fazer por partes:

```powershell
powershell -ExecutionPolicy Bypass -File tools\pull_training_data.ps1
powershell -ExecutionPolicy Bypass -File tools\retrain_phone_models.ps1
```

O projeto ja tem um ambiente separado em `tools\training_env`.
O retreino tenta usar esse ambiente primeiro, para nao baguncar o ambiente Python do prototipo antigo.

Antes de trocar os modelos do Android, confira se a pasta gerada tem:

- `static_model.onnx`
- `static_labels.txt`
- `dynamic_model.onnx`
- `dynamic_labels.txt`

Se so aparecer `.pkl`, instale as dependencias abaixo no ambiente de treino e rode novamente.
Para o Android usar o modelo novo, precisa ter `.onnx`.

Arquivos gerados pelo celular:

- `visuall_libras_phone_dataset.csv`: letras estaticas, 42 features.
- `visuall_libras_dynamic_phone_dataset.csv`: letras dinamicas, 420 features.

Quando o retreino ficar bom e tiver amostras do celular suficientes, copie para `app/src/main/assets`:

- `static_model.onnx`
- `static_labels.txt`
- `dynamic_model.onnx`
- `dynamic_labels.txt`

Nao troque os assets automaticamente sem testar o relatorio gerado.
Quando for a hora de instalar modelos novos, use o instalador seguro:

```powershell
powershell -ExecutionPolicy Bypass -File tools\apply_retrained_models.ps1
```

Esse comando apenas valida. Para copiar de verdade para o app, use:

```powershell
powershell -ExecutionPolicy Bypass -File tools\apply_retrained_models.ps1 -Apply
```

Ele cria backup dos modelos atuais em `model_backups/assets_*`.

Dependencias para gerar ONNX, se precisar recriar o ambiente:

```powershell
tools\training_env\Scripts\python.exe -m pip install -r tools\requirements_training.txt
```

Observacao importante: se o retreino mostrar `Phone estatico: 0 amostras` e `Phone dinamico: 0 amostras`, ele serviu apenas para validar o caminho tecnico. A melhoria real da leitura vem depois de coletar amostras no celular.

O verificador `tools\check_onnx_models.py` cria um arquivo `onnx_check.txt` dentro da pasta do modelo gerado.
O diagnostico `tools\evaluate_training_readiness.py` cria um arquivo `training_decision.txt` dentro da pasta do modelo gerado.

## Usando o Google Drive

O Drive tem fotos e videos antigos do VisuAll. Para gastar menos tempo e evitar baixar arquivo por arquivo pelo Codex, baixe a pasta `VisuAll - FIAP Challenge` pelo navegador e coloque em:

```text
VisuAll_Android\visuall_app\drive_exports\VisuAll - FIAP Challenge
```

Depois rode:

```powershell
powershell -ExecutionPolicy Bypass -File tools\prepare_drive_dataset.ps1 -InventoryOnly
```

Isso conta imagens/videos por letra.

Para transformar o Drive em CSV de treino:

```powershell
powershell -ExecutionPolicy Bypass -File tools\prepare_drive_dataset.ps1
```

Para importar so as letras criticas:

```powershell
powershell -ExecutionPolicy Bypass -File tools\prepare_drive_dataset.ps1 -CriticalOnly
```

Se faltar OpenCV/MediaPipe, use um Python com essas dependencias ou instale:

```powershell
python -m pip install -r tools\requirements_drive_import.txt
```

Para juntar dados do celular com dados importados do Drive:

```powershell
tools\training_env\Scripts\python.exe tools\merge_training_exports.py
```

Isso cria uma pasta `training_exports\visuall_training_merged_*`, que o retreino consegue usar automaticamente.
