# 🐍 Quill — Ficha Interativa de Tormenta 20

App em **Streamlit** feito pra uma ficha automatica e interativa.  
Contém a ficha base, desde os atributos principais até os ataques e o que influencia em cada um deles.

---

## ⚙️ Tecnologias

| Lib | Uso |
|-----|-----|
| **Streamlit** | Interface principal |
| **Pandas / NumPy** | Controle de dados da ficha |
| **Pillow (PIL)** | Exibição de imagens |
| **Folium / Streamlit-Folium** | Mapas interativos |
| **Branca** | Elementos customizados nos mapas |
| **Módulos locais** | `ataques_quill.py`, onde mora a lógica de combate da Quill |

---

## 📦 Instalação

Clona o repositório e instala as dependências:

```bash
git clone https://github.com/AaronPrograms/quill.git
cd quill
pip install -r requirements.txt
```

---

## ▶️ Como rodar

```bash
streamlit run quill.py
```

Isso vai abrir o app direto no navegador.  
(O Streamlit cria um servidor local automaticamente — só clicar no link que aparece no terminal.)

---

## 🧪 Estrutura do projeto

```
📁 quill/
├── quill.py                # app principal
├── ataques_quill.py        # Funções para o ataque armado
├── artonmapa.png           # Mapa do continente Arton de Tormenta
├── quill.png               # Desenho da personagem goblinoide
├── vinya.jpeg              # Imagem de uma personagem da historia
├── pericias.csv            # CSV com pericias e atributos
└── requirements.txt
```

---

## 🧬 Sobre a Quill

> “Descubra. Teste. Toque. Misture. Aprenda.”

Quill é uma goblin de Lamnor que ouviu o chamado de Sszzaas e agora busca seu lugar em Arton.

---

## 🖤 Licença

Livre pra usar, adaptar e melhorar.  

---

**Feito por:** [Aaron Albrecht](https://github.com/AaronPrograms)
