# Guia rapido: Kotlin, emulador e limpeza do VisuAll

Este arquivo e um roteiro para explicar o projeto para a equipe e tambem para estudar o basico sem depender da IA fazendo tudo sozinha.

## 1. O que abrir no Android Studio

Abra esta pasta:

```text
C:\Users\julio\Downloads\Codes\VisuAll_Android\VisuAll_Android\visuall_app
```

Nao abra a pasta de cima, porque ela tem outra `VisuAll_Android` dentro. O projeto Android real e a pasta que contem `settings.gradle`, `build.gradle`, `gradlew.bat` e a pasta `app`.

## 2. Como o app esta dividido

- `MainActivity.kt`: entrada do app. Pede permissoes e carrega a navegacao.
- `CameraFragment.kt`: camera normal. Controla foto, video, zoom, flash, galeria, virar camera e botao para entrar em Libras.
- `LibrasFragment.kt`: tela do modo Libras. Controla botoes, resposta por texto/audio, historico, calibracao e troca entre alfabeto/corpo.
- `LibrasAnalyzer.kt`: motor de reconhecimento. Recebe imagens da camera, usa MediaPipe, ONNX e TensorFlow Lite, e devolve letras/gestos.
- `HistoryBottomSheet.kt`: janela do historico da conversa.
- `ScanFrameView.kt`, `VerticalSeekBar.kt`, `VerticalZoomSlider.kt`: componentes visuais pequenos.

Resumo simples para falar:

```text
MainActivity abre o app.
CameraFragment mostra a camera normal.
LibrasFragment mostra o modo Libras.
LibrasAnalyzer tenta entender mao/corpo.
```

## 3. O minimo de Kotlin que voce precisa entender

Um botao normalmente aparece assim:

```kotlin
binding.btnExitLibras.setOnClickListener {
    exitLibrasMode()
}
```

Traducao:

- `binding.btnExitLibras`: pega o botao que existe no XML.
- `setOnClickListener`: define o que acontece quando clicar.
- `exitLibrasMode()`: chama a funcao que volta para a camera normal.

Uma funcao aparece assim:

```kotlin
private fun exitLibrasMode() {
    // comandos aqui dentro
}
```

Traducao:

- `private`: usada so dentro deste arquivo.
- `fun`: funcao.
- `exitLibrasMode`: nome da funcao.

Uma variavel aparece assim:

```kotlin
private var modoAtual = LibrasAnalyzer.Modo.ALFABETO
```

Traducao:

- `var`: pode mudar.
- `modoAtual`: guarda se o app esta no modo alfabeto ou corpo.

## 4. Como funciona o botao `<`

Arquivo da tela:

```text
app/src/main/res/layout/fragment_libras.xml
```

La existe o botao visual:

```xml
android:id="@+id/btn_exit_libras"
android:text="&lt;"
```

Arquivo do comportamento:

```text
app/src/main/java/com/visuall/app/libras/LibrasFragment.kt
```

O clique esta aqui:

```kotlin
binding.btnExitLibras.setOnClickListener { exitLibrasMode() }
```

A funcao `exitLibrasMode()` faz tres coisas:

1. Fecha o analisador de Libras.
2. Desliga a camera do modo Libras.
3. Navega para `nav_camera`, que e a camera principal.

Importante: o botao nao deve chamar `finish()`, porque `finish()` fecha o app. Ele deve navegar para a camera.

## 5. Como rodar no emulador do Android Studio

1. Abra o Android Studio.
2. Abra a pasta `visuall_app`.
3. Espere o Gradle sincronizar.
4. No topo, clique onde aparece o nome do dispositivo.
5. Escolha ou crie um emulador em `Device Manager`.
6. Modelo recomendado: Pixel 6, Pixel 7 ou qualquer Android com API 34.
7. Clique no triangulo verde `Run`.

Observacao importante: camera no emulador pode funcionar com webcam do PC, mas reconhecimento de Libras pode ficar pior que no celular real, porque luz, atraso e enquadramento mudam.

## 6. Como testar cada parte do app

Teste basico:

1. Abrir app.
2. Permitir camera e microfone.
3. Testar foto.
4. Testar video.
5. Testar zoom.
6. Entrar no modo Libras pelo botao de personagem/maos.
7. Testar o botao `<` e confirmar que volta para a camera normal.
8. Entrar de novo no modo Libras.
9. Testar modo alfabeto.
10. Testar modo corpo.
11. Testar responder por texto.
12. Testar responder por audio.
13. Testar historico.

## 7. O que pesa no projeto

O Kotlin nao pesa quase nada. O peso vem de:

- `app/build/`: arquivos gerados pelo Gradle. Pode apagar e gerar de novo.
- `release_demo_v2/`: pacote de demonstracao.
- `Versoes_Android/`: APKs e pacotes de versoes.
- `drive_exports/`: dados importados para treino.
- `training_exports/`: dados coletados para treino.
- `tools/drive_env/` e `tools/training_env/`: ambientes Python locais, se existirem.
- prints `visuall_*.png`: imagens de verificacao visual.

O app de verdade precisa principalmente de:

- `app/src/main/java/`
- `app/src/main/res/`
- `app/src/main/assets/`
- `build.gradle`
- `settings.gradle`
- `gradlew.bat`
- `gradle/`

## 8. O que nao pode remover sem testar

Nao remover sem entender:

- `hand_landmarker.task`: detecta maos.
- `pose_landmarker_lite.task`: detecta corpo.
- `static_model.onnx`: modelo de letras paradas.
- `dynamic_model.onnx`: modelo de letras com movimento.
- `body_model.tflite`: modelo de sinais corporais.
- `body_labels.txt`, `static_labels.txt`, `dynamic_labels.txt`: nomes das classes dos modelos.
- dependencias MediaPipe, ONNX Runtime e TensorFlow Lite no `app/build.gradle`.

## 9. Como afunilar o codigo sem quebrar tudo

Ordem segura:

1. Primeiro limpar arquivos gerados e de demo, nao codigo.
2. Depois separar arquivos grandes, como `LibrasFragment.kt` e `LibrasAnalyzer.kt`, em partes menores.
3. Depois criar nomes mais claros para funcoes.
4. Depois testar no emulador e no celular real.
5. So depois mexer na IA.

Nao faca varias mudancas de uma vez. Mude uma parte, rode o app, veja se quebrou.

## 10. Como usar o Claude Pro sem ficar dependente

Use a IA como professor, nao como piloto automatico. Bons pedidos:

```text
Explique este arquivo em portugues simples, funcao por funcao.
Nao reescreva o codigo ainda.
Depois me faca 5 perguntas para ver se eu entendi.
```

```text
Quero mexer no botao btnExitLibras.
Mostre onde ele aparece no XML e onde o clique dele aparece no Kotlin.
Explique o que posso mudar com baixo risco.
```

```text
Analise este trecho e diga o que pode ser separado em funcoes menores.
Nao remova funcionalidade.
```

Evite pedir:

```text
Refaz tudo.
Melhora tudo.
Deixa perfeito.
```

Esses pedidos geram codigo grande e dificil de defender para a equipe.

## 11. Resposta honesta para a equipe

Voce pode dizer:

```text
Eu ainda estou aprendendo Kotlin. O que eu ja entendo e a estrutura principal: MainActivity abre o app, CameraFragment cuida da camera normal, LibrasFragment cuida da tela de Libras e LibrasAnalyzer cuida da leitura de mao/corpo. O botao de voltar no modo Libras nao deve fechar o app; ele deve encerrar o analisador e navegar de volta para a camera principal. Agora estou afunilando o projeto separando codigo real, arquivos gerados e arquivos de treino/demo.
```

