# Treino do modo corpo

O modo corpo atual reconhece poucos sinais:

- AJUDAR
- COMPUTADOR
- CONVERSAR
- PESSOA
- SURDO
- NEUTRO

## Fonte pesquisada

A fonte mais util para corpo/movimento foi o V-LIBRASIL. O indice publico tem 4.089 videos e 1.364 sinais. Para os sinais atuais do app, o manifesto local encontrou:

- AJUDAR: 3 videos
- COMPUTADOR: 3 videos
- CONVERSAR: 9 videos usando Comunicar, Bater papo e Conversar consigo mesmo
- PESSOA: 3 videos
- SURDO: 3 videos

O servidor de video do V-LIBRASIL retornou erro 502 no download direto pelo terminal, entao o fluxo esta preparado para usar videos baixados manualmente pelo navegador ou enviados pelo Drive.

## Fluxo

1. Criar manifesto:

```powershell
tools\drive_env\Scripts\python.exe tools\create_v_librasil_body_manifest.py
```

2. Tentar baixar os videos automaticamente:

```powershell
powershell -ExecutionPolicy Bypass -File tools\download_v_librasil_body_videos.ps1
```

Se o servidor bloquear, baixe os videos pelo navegador e coloque assim:

```text
body_exports\v_librasil_raw\SURDO\video1.mp4
body_exports\v_librasil_raw\AJUDAR\video1.mp4
body_exports\v_librasil_raw\COMPUTADOR\video1.mp4
body_exports\v_librasil_raw\CONVERSAR\video1.mp4
body_exports\v_librasil_raw\PESSOA\video1.mp4
```

3. Extrair landmarks de pose + maos:

```powershell
tools\drive_env\Scripts\python.exe tools\import_body_landmarks.py body_exports\v_librasil_raw
```

4. Treinar novo TFLite de corpo:

```powershell
python tools\train_body_model.py --training-dir training_exports\visuall_body_training_YYYYMMDD_HHMMSS
```

5. Aplicar no app:

```powershell
powershell -ExecutionPolicy Bypass -File tools\apply_body_model.ps1 -ModelDir model_exports\body_retrain_YYYYMMDD_HHMMSS -Apply
```

## Observacao

O treino de corpo precisa de TensorFlow. O ambiente antigo do prototipo esta apontando para um Python que nao existe mais, entao sera necessario recriar um ambiente de treino de corpo antes do passo 4 se ainda nao houver TensorFlow instalado.
