import random
import streamlit as st

st.set_page_config(page_title="Ranqueador", page_icon="🏆")

DEFAULT_LIST = """Nana Osaki
Nana Komatsu
Ren Honjo
Takumi Ichinose
Yasushi Takagi
Nobuo Terashima
Shinichi Okazaki
Reira Serizawa
Junko Saotome
Shoji Endo"""


def parse_items(text):
    return [line.strip() for line in text.splitlines() if line.strip()]


def prepare_next_ranking_question():
    while st.session_state.current_item is None:
        if not st.session_state.remaining_items:
            st.session_state.stage = "review_choice"
            return

        next_item = st.session_state.remaining_items.pop(0)

        if not st.session_state.rank:
            st.session_state.rank.append(next_item)
            continue

        st.session_state.current_item = next_item
        st.session_state.left = 0
        st.session_state.right = len(st.session_state.rank)

    if st.session_state.left >= st.session_state.right:
        st.session_state.rank.insert(
            st.session_state.left,
            st.session_state.current_item
        )
        st.session_state.current_item = None
        prepare_next_ranking_question()


def start_ranking(items, seed):
    rng = random.Random(seed)
    shuffled_items = items.copy()
    rng.shuffle(shuffled_items)

    st.session_state.stage = "ranking"
    st.session_state.original_items = items
    st.session_state.remaining_items = shuffled_items
    st.session_state.rank = []
    st.session_state.current_item = None
    st.session_state.left = 0
    st.session_state.right = 0
    st.session_state.question_count = 0
    st.session_state.review_index = 0
    st.session_state.review_pass = 1
    st.session_state.review_passes = 1
    st.session_state.swaps_this_pass = 0

    prepare_next_ranking_question()


def answer_ranking_question(winner):
    middle = (st.session_state.left + st.session_state.right) // 2

    if winner == "new_item":
        st.session_state.right = middle
    else:
        st.session_state.left = middle + 1

    st.session_state.question_count += 1
    prepare_next_ranking_question()


def start_review(passes):
    st.session_state.stage = "review"
    st.session_state.review_index = 0
    st.session_state.review_pass = 1
    st.session_state.review_passes = passes
    st.session_state.swaps_this_pass = 0


def answer_review_question(winner):
    i = st.session_state.review_index

    if winner == "lower":
        st.session_state.rank[i], st.session_state.rank[i + 1] = (
            st.session_state.rank[i + 1],
            st.session_state.rank[i],
        )
        st.session_state.swaps_this_pass += 1

    st.session_state.question_count += 1
    st.session_state.review_index += 1

    if st.session_state.review_index >= len(st.session_state.rank) - 1:
        if (
            st.session_state.swaps_this_pass == 0
            or st.session_state.review_pass >= st.session_state.review_passes
        ):
            st.session_state.stage = "done"
        else:
            st.session_state.review_pass += 1
            st.session_state.review_index = 0
            st.session_state.swaps_this_pass = 0


def ranking_as_text(rank):
    lines = []
    for position, item in enumerate(rank, start=1):
        lines.append(f"{position} - {item}")
    return "\n".join(lines)


if "stage" not in st.session_state:
    st.session_state.stage = "setup"


st.title("Ranqueador de Lista")

if st.session_state.stage == "setup":
    st.write("Cole uma lista com um item por linha. Depois responda às comparações.")

    text = st.text_area(
        "Itens para ranquear",
        value=DEFAULT_LIST,
        height=250,
    )

    seed = st.number_input(
        "Seed do embaralhamento",
        value=42,
        step=1,
    )

    if st.button("Começar ranking"):
        items = parse_items(text)

        if len(items) < 2:
            st.error("Coloque pelo menos 2 itens.")
        else:
            start_ranking(items, seed)
            st.rerun()


elif st.session_state.stage == "ranking":
    rank = st.session_state.rank
    current_item = st.session_state.current_item
    middle = (st.session_state.left + st.session_state.right) // 2
    opponent = rank[middle]

    st.write(f"Pergunta número: {st.session_state.question_count + 1}")
    st.write("Qual você prefere?")

    col1, col2 = st.columns(2)

    with col1:
        if st.button(current_item, use_container_width=True):
            answer_ranking_question("new_item")
            st.rerun()

    with col2:
        if st.button(opponent, use_container_width=True):
            answer_ranking_question("opponent")
            st.rerun()

    with st.expander("Ranking parcial"):
        st.text(ranking_as_text(rank))


elif st.session_state.stage == "review_choice":
    st.subheader("Ranking inicial pronto")

    st.text(ranking_as_text(st.session_state.rank))

    st.write("Agora você pode revisar vizinhos para corrigir inversões locais.")

    col1, col2, col3 = st.columns(3)

    with col1:
        if st.button("Finalizar sem revisão"):
            st.session_state.stage = "done"
            st.rerun()

    with col2:
        if st.button("Revisar vizinhos 1 vez"):
            start_review(passes=1)
            st.rerun()

    with col3:
        if st.button("Revisar vizinhos 2 vezes"):
            start_review(passes=2)
            st.rerun()


elif st.session_state.stage == "review":
    i = st.session_state.review_index
    upper_item = st.session_state.rank[i]
    lower_item = st.session_state.rank[i + 1]

    st.write(
        f"Revisão dos vizinhos — passada "
        f"{st.session_state.review_pass}/{st.session_state.review_passes}"
    )

    st.write(f"Comparando posições {i + 1} e {i + 2}:")
    st.write("Qual você prefere?")

    col1, col2 = st.columns(2)

    with col1:
        if st.button(upper_item, use_container_width=True):
            answer_review_question("upper")
            st.rerun()

    with col2:
        if st.button(lower_item, use_container_width=True):
            answer_review_question("lower")
            st.rerun()

    with st.expander("Ranking parcial"):
        st.text(ranking_as_text(st.session_state.rank))


elif st.session_state.stage == "done":
    st.subheader("Ranking final")

    final_text = ranking_as_text(st.session_state.rank)
    st.text(final_text)

    st.write(f"Total de perguntas respondidas: {st.session_state.question_count}")

    st.download_button(
        label="Baixar ranking em .txt",
        data=final_text,
        file_name="ranking.txt",
        mime="text/plain",
    )

    if st.button("Fazer outro ranking"):
        st.session_state.stage = "setup"
        st.rerun()
