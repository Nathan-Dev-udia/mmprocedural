# Pendências

Anotações provisórias enquanto as pendências não estão nas GitHub Issues (regra 16 do `ARCHITECTURES_GUIDE.md`).

## GitHub CLI sem login (15/12/2026)

O `gh` 2.106.1 foi instalado via winget em `C:\Program Files\GitHub CLI\gh.exe`, mas o login não foi concluído: o código de autorização não chegou. Para continuar:

1. Rodar `& "C:\Program Files\GitHub CLI\gh.exe" auth login --web` (ou só `gh auth login --web` depois de reiniciar o VS Code, para o PATH novo valer).
2. Abrir uma issue com as pendências do Omnitrix abaixo e apagar esta seção.
3. Trocar os links para `doc/PENDENCIAS.md` que ainda existem (`README.md`, `dados/livros/ben10_mestre.md` e os guias `PREPARACAO_*.md`) por um link para as Issues, quando este arquivo deixar de existir.

## Ben 10: Omnitrix (em validação)

- **Omnitrix (refeito em 11/12/2026, decisão do usuário):** o poder é do **relógio**, não do portador: Dispositivo com a falha **Removível** (Morfar 2 + Metamorfo: 10 PP + modelo do relógio + **metade do NP de cada alien**, –1 PP a cada 5). Cada forma é uma **ficha fixa** da espécie, com NP, arquétipo e estilo fixos (`FORMAS_DO_OMNITRIX` no script) e semente própria: Quatro Braços sai igual para qualquer portador. **Quem limita o NP do alien é o modelo do relógio** (variante do estilo, `MODELOS_DO_OMNITRIX`: Protótipo até NP 8, Omnitrix 10 (+2 PP), evoluído 12 (+4), supremo 14 (+6)), não o NP do portador: um humano NP 6 pode ter um alien NP 10. Isso passa do Metamorfo do livro (forma com mais PP que o personagem), daí o preço maior por alien. Progressão: PP de aventura compram aliens novos e upgrades; o mestre pode dar modelo novo pela história. NP das espécies: 6 Pyronite, Tetramand, Galvan; 8 Kineceleran, Petrosapiano, Lepidopterrano; 10 Necrofriggiano, Metanosiano, Auguraviano; 12 Arburiano, Osmosiano, Anodita; 14 Appoplexiano. A forma não paga o Omnitrix de novo. Formas na criação = metade do NP, com as preferidas do estilo primeiro. **Recarga em rodadas [Casa]** (o playtest não tem regra de Omnitrix): a forma dura 10 rodadas (uma cena fora de combate) e o relógio recarrega por 10; a complicação deixa o mestre cortar antes. Código: `core/geracao/player/formas.py`, `custo_removivel` em `core/poderes.py`. **Conferir:** se metade do NP por alien é o preço certo para um alien mais forte que o portador, se 10 rodadas é a medida certa, a tabela de NP das espécies e os cartões das formas num navegador de verdade.
  - **Pendências do Omnitrix (11/12/2026):**
    - **Navegador:** o campo *Modelo do relógio* (variante dos estilos do Portador) e os cartões das formas não foram abertos num navegador de verdade, só testados no Python.
    - **Preços [Casa] para validar na mesa:** metade do NP por alien, +2 PP por degrau de modelo (`MODELOS_DO_OMNITRIX`) e a tabela de NP, arquétipo e estilo de cada espécie (`FORMAS_DO_OMNITRIX`). Todos foram escolhas do Claude, sem teste na mesa.
    - **Fichas dos aliens não congeladas:** saem do gerador com semente fixa. Se uma regra do gerador mudar, a ficha do alien muda junto. Se a mesa quiser fichas imutáveis, gravar as fichas prontas num JSON.
    - **Progressão no site:** o gerador só cria o portador no início (metade do NP em aliens). Comprar um alien novo com PP de aventura ou fazer upgrade do relógio é só regra de mesa; não há tela para isso.
    - **Escudo do Mestre:** levar a tabela de modelos, o preço por alien e a regra das 10 rodadas para o escudo quando ele for feito.
