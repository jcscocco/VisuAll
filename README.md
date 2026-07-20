# VisuAll / JOVI

## Sobre o projeto

O **VisuAll/JOVI** é um projeto pessoal e acadêmico voltado à acessibilidade, desenvolvido para estudar tecnologia e criar uma solução com impacto real.

A proposta é aplicar conceitos de inteligência artificial, visão computacional e reconhecimento visual em um protótipo Android voltado à tradução e interpretação de sinais de Libras pela câmera do celular.

Este projeto representa uma etapa importante da minha evolução técnica, unindo aprendizado prático, organização de projeto, testes com modelos e desenvolvimento assistido por IA generativa.

## Objetivo

Criar uma solução tecnológica com foco em acessibilidade, explorando como visão computacional e inteligência artificial aplicada podem auxiliar na comunicação e inclusão.

## O que existe nesta versão

- Câmera inicial com foto, vídeo, galeria, zoom vertical, flash e troca de câmera.
- Modo Libras com reconhecimento de letras estáticas e dinâmicas.
- Modo Corpo experimental para sinais corporais.
- Resposta por texto ou fala, com reprodução em voz alta.
- Histórico de conversa com copiar, compartilhar e limpar.
- Calibração local para coletar amostras reais do usuário.
- Ferramentas de treino para importar dados, retreinar modelos e aplicar assets no app.

## Tecnologias utilizadas

- Python
- OpenCV
- MediaPipe
- TensorFlow/Keras
- NumPy
- IA generativa como apoio ao desenvolvimento

## Conceitos aplicados

- Visão computacional
- Processamento de imagens
- Reconhecimento visual
- Organização de projeto
- Desenvolvimento assistido por IA
- Acessibilidade aplicada à tecnologia

## Estrutura principal

```text
VisuAll/
├── app/                 # código do aplicativo Android
├── app/src/main/assets/ # modelos e labels usados no app
├── tools/               # scripts de importação, treino e aplicação dos modelos
├── model_exports/       # exportações de modelos
├── training_exports/    # dados e recursos de treino
├── gradle/              # wrapper do Gradle
└── README.md
```

## Como abrir no Android Studio

1. Abra a pasta do projeto no Android Studio.
2. Confira o SDK Android 34 e Build Tools 34.0.0.
3. Sincronize o Gradle.
4. Rode a configuração `app` em um celular Android com depuração USB.

## Build local

```bash
./gradlew assembleDebug
```

No Windows:

```bash
.\gradlew.bat assembleDebug
```

O APK debug gerado fica em:

```text
app/build/outputs/apk/debug/app-debug.apk
```

## Demonstração

Este repositório contém imagens do protótipo em funcionamento, como telas da câmera, calibração, treino e fluxo visual do aplicativo.

Exemplo:

```md
![Tela do aplicativo](./device-screen.png)
```

## Aprendizados

Durante o desenvolvimento do VisuAll/JOVI, aprofundei meus estudos em visão computacional, organização de projetos e uso de modelos para reconhecimento visual.

Também pratiquei a construção de uma solução com propósito social, pensando em acessibilidade, experiência do usuário e formas de transformar uma ideia em um protótipo funcional.

O projeto ainda está em evolução, mas já representa meu interesse em desenvolver aplicações práticas com tecnologia, aprendizado contínuo e impacto real.

## Observações

Esta versão é um protótipo em evolução. O reconhecimento de letras dinâmicas e o modo corporal ainda precisam de mais amostras reais para melhorar a robustez em diferentes celulares, condições de luz e enquadramentos.

## Status do projeto

Projeto pessoal e acadêmico em desenvolvimento, criado para aprendizado técnico e aplicação prática de visão computacional em uma solução com foco em acessibilidade.

