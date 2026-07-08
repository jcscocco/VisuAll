# VisuAll / Jovi

Aplicativo Android do projeto VisuAll, focado em acessibilidade e traducao de Libras usando a camera do celular.

## O que existe nesta versao

- Camera inicial com foto, video, galeria, zoom vertical, flash e troca de camera.
- Modo Libras com reconhecimento de letras estaticas e dinamicas.
- Modo Corpo experimental para sinais corporais.
- Resposta por texto ou fala, com reproducao em voz alta.
- Historico de conversa com copiar, compartilhar e limpar.
- Calibracao local para coletar amostras reais do usuario.
- Ferramentas de treino para importar dados, retreinar modelos e aplicar assets no app.

## Estrutura principal

- `app/`: codigo Android.
- `app/src/main/assets/`: modelos e labels usados no app.
- `tools/`: scripts de importacao, treino e aplicacao dos modelos.
- `gradle/`, `gradlew`, `gradlew.bat`: wrapper do Gradle.

## Como abrir no Android Studio

1. Abra a pasta `visuall_app` no Android Studio.
2. Confira o SDK Android 34 e Build Tools 34.0.0.
3. Sincronize o Gradle.
4. Rode a configuracao `app` em um celular Android com depuracao USB.

## Build local

```powershell
.\gradlew.bat assembleDebug
```

O APK debug gerado fica em:

```text
app/build/outputs/apk/debug/app-debug.apk
```

## Observacoes

Esta versao e um prototipo em evolucao. Letras dinamicas e modo corporal precisam de mais amostras reais para melhorar a robustez em diferentes celulares, luzes e enquadramentos.
