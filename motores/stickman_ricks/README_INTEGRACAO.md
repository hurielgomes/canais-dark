# Stickman Ricksclips — integração inicial

Esta pasta contém uma cópia preservada do **Ricks Clips Style Kit** recebido como material de referência, em `original/`.

## Regra desta integração

- `original/` é a fonte de verdade do motor visual nesta primeira fase.
- Não simplificar nem reescrever personagens, engine Three.js, cenas Blender, câmera, iluminação, render ou legendas originais.
- Não misturar o Animated Shorts Kit nesta etapa.
- O foco editorial inicial é humor narrativo com histórias, conflitos e reviravoltas. Ciência é uma possibilidade secundária, sem alterar o motor visual.
- Adaptar somente as entradas/saídas necessárias para a Fábrica: roteiro aprovado, áudio gerado pelos provedores já existentes, temporização, arquivos do projeto e saída final.
- Preservar `LICENSE` e `THIRD_PARTY_NOTICES.md` do kit original.

## Estado

**Incorporado como material-fonte; ainda não habilitado para produção.** A Fábrica só deve marcar `stickman_ricks` como `active` depois de existir um fluxo local completo, testado, que gere MP4 sem depender de serviços pagos obrigatórios.

## Estrutura original

- `original/characters/`: personagens 2D em cartões/cutouts.
- `original/engine/web/`: mundo Three.js, movimento, pintura e template de cena.
- `original/blender/`: construção e exportação dos cenários 3D.
- `original/tools/`: preparação de projeto, voz original opcional, temporização, legendas, build e render local.
- `original/docs/`, `original/RULEBOOK.md`: especificação visual e regras originais.

## Próxima fase técnica

1. Mapear o contrato de roteiro/áudio/legendas da Fábrica para o formato de projeto do kit.
2. Reutilizar VoiceBox/Kokoro como entrada de áudio, sem tornar ElevenLabs obrigatório.
3. Confirmar se a temporização de palavras pode consumir o áudio existente ou se precisa de alinhador local.
4. Automatizar a criação de `story.js` e do mundo a partir de roteiro aprovado, sem modificar o renderer original.
5. Executar um teste local 9:16, revisar stills de todos os planos, rodar QA e validar MP4; depois repetir em 16:9.

Não declarar o motor pronto enquanto qualquer etapa acima estiver pendente.
