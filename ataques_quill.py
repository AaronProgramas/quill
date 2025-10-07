import random
import math
from datetime import datetime
from html import escape
import pandas as pd
import numpy as np

def rolar_pericia(nome: str, total: int) -> dict:
    """Rola 1d20 + total para teste de perícia."""
    d20 = random.randint(1, 20)
    return {
        "Habilidade": f"Perícia – {nome}",
        "Rolagens": [d20],            # mostra o d20
        "Ataque": d20 + int(total),   # 'show_result' exibe como Ataque/Teste
    }

def dado(faces: int, vezes: int = 1) -> list[int]:
    """Rola 'vezes' dados de 'faces' e retorna a lista com os resultados."""
    return [random.randint(1, faces) for _ in range(vezes)]

def mod(atr: int) -> int:
    """Modificador de atributo: floor((atributo-10)/2)."""
    return (atr - 10) // 2

class ataque_armado:

    def foice_alquimica():
        rols = dado(6, 1)
        roll_20 = dado(20)[0]
        crit_threshold = 20
        crit_rols = dado(8,3)
        if roll_20 >= crit_threshold:
            return {
            "Habilidade": "Foice com Injeção Alquímica",
            "Alcance": "Pessoal",
            "Descrição": "A verdadeira Presa da Serpente (CRIT)",
            "D20": roll_20,
            "Rolagem de Ataque": roll_20,
            "Rolagens": crit_rols,
            "Dano": sum(crit_rols),
            }
        else:
            return {
            "Habilidade": "Foice com Injeção Alquímica",
            "Alcance": "Pessoal",
            "Descrição": "Ataque armado cortante",
            "D20": roll_20,
            "Rolagem de Ataque": roll_20,
            "Rolagens": rols,
            "Dano": sum(rols),
            }
        
    def foice():
        rols = dado(6, 1)
        roll_20 = dado(20)[0]
        crit_threshold = 20
        crit_rols = dado(8,3)
        if roll_20 >= crit_threshold:
            return {
            "Habilidade": "Foice",
            "Alcance": "Pessoal",
            "Descrição": "Ataque tenebroso e devastador (CRIT)",
            "D20": roll_20,
            "Rolagem de Ataque": roll_20,
            "Rolagens": crit_rols,
            "Dano": sum(crit_rols)+12,
            }
        else:
            return {
            "Habilidade": "Foice",
            "Alcance": "Pessoal",
            "Descrição": "Ataque armado cortante",
            "D20": roll_20,
            "Rolagem de Ataque": roll_20,
            "Rolagens": rols,
            "Dano": sum(rols),
            }
        
    def adaga():
        rols = dado(4, 1)
        roll_20 = dado(20)[0]
        crit_threshold = 19
        crit_rols = dado(4, 2)
        if roll_20 >= crit_threshold:
            return {
            "Habilidade": "Adaga",
            "Alcance": "Pessoal",
            "Descrição": "Ataque tenebroso e devastador (CRIT)",
            "D20": roll_20,
            "Rolagem de Ataque": roll_20,
            "Rolagens": crit_rols,
            "Dano": sum(crit_rols),
            }
        else:
            return {
            "Habilidade": "Adague",
            "Alcance": "Pessoal",
            "Descrição": "Ataque armado perfurante",
            "D20": roll_20,
            "Rolagem de Ataque": roll_20,
            "Rolagens": rols,
            "Dano": sum(rols),
            }