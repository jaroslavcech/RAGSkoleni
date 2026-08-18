from langchain_text_splitters import RecursiveCharacterTextSplitter

# Load example document
with open("markdown.md") as f:
    state_of_the_union = f.read()

text_splitter = RecursiveCharacterTextSplitter(
    # Set a really small chunk size, just to show.
    chunk_size=400,
    chunk_overlap=10,
    length_function=len,
    is_separator_regex=False,
)
texts = text_splitter.create_documents([state_of_the_union])
for index, document in enumerate(texts):
    print(f"\n--- Chunk {index} ---")
    print(document.page_content)