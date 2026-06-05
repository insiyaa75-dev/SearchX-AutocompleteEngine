#========= SearchX - Intelligent Search & Autocomplete Engine =========#


###  Trie Data Structure  ###

#--> Trie Node

class TrieNode:

    ### For a single node in the Trie
    ### Each node holds:
    #                   - Children: A dictionary mapping a character to the next node
    #                   - is_end_of_word: Is True if a word ends at this node
    #                   - frequency: Counts how many times this word was inserted


    def __init__(self): 
        self.children={}
        self.is_end_of_word=False
        self.frequency=0


#--> Main Trie structure with insert, search and autocomplete

class Trie:

    def __init__(self):
        self.root = TrieNode()       # starts with an empty root node


    #--> Insert a word into the trie
    def insert(self,word):
        word = word.lower().strip()   # lowercase and strip spaces for uniformity
        node = self.root


        for char in word:
            if char not in node.children:
                node.children[char]= TrieNode()  # creates a node if missing
            
            node = node.children[char]   # else shifts to next node

        node.is_end_of_word = True      # end of word reached
        node.frequency+=1               # increases frequency count


    #--> Search for a word in the trie
    def search (self,word):
        word = word.lower().strip()   # for uniformity
        node = self.root

        for char in word:
            if char not in node.children:
                return False    # character not found in trie --> word doesn't exist
            else:
                node = node.children[char]   # else shifts to next node

        return node.is_end_of_word    #returns True if a word ends at the input word given.
    

    #--> Autocomplete feature (returns all matching words given a prefix)
    def autocomplete(self,prefix):
        prefix = prefix.lower().strip()   # for uniformity
        node = self.root

        for char in prefix:
            if char not in node.children:
                return []   # prefic doesn't  exist at all
            else:
                node = node.children[char]   # else shifts to next node

        results=[]
        self.collect_all_words(node, prefix, results)  #  Collect all words below the node where the prefix ends

        results.sort(key=lambda x:x[1], reverse=True)  #sort words by frequency in descending order

        return results

    def collect_all_words(self, node, current_word, results):
        # A recursive helper function that walks all paths from a node and collects complete words along with their frequency.

        if node.is_end_of_word:
            results.append((current_word,node.frequency)) # Base case: Once end of a word reached, adds it to results

        
        for char,next_node in node.children.items():
            self.collect_all_words(next_node, current_word + char, results)  # Recursive case: Builds on the word 

    def get_all_words(self):
        # Helper function for spell correction --> Gets all words in the trie
        all_words=[]
        self.collect_all_words(self.root,"", all_words)

        list_of_all_words=[]
        for word,freq in all_words:
            list_of_all_words.append(word)
        return list_of_all_words
    


#--> Document reader: Reads a block of text or a file  and inserts every word into the trie.
def index_text(trie,text):
    import re   # Regex: module for text processing to clean up puntuations from the words

    words=re.findall(r"[a-zA-Z]+",text)  # Finds any sequence of letters in upper or lower case and ignores everything else.
    for word in words:
        trie.insert(word)

    return len(words) # count for how many words inserted

#--> Search History: Tracks every query the user typed during this session.
#    Stores each query alongside a timestamp so the user can review what
#    they searched and re-run any past query instantly.

from datetime import datetime   # used to record when each search happened

class SearchHistory:

    def __init__(self, max_entries=50):
        # max_entries caps how many past searches we keep to avoid the list growing forever in a long session.
        self.history = []           # list of (query_string, timestamp) tuples
        self.max_entries = max_entries

    def record(self, query):
        # Called every time the user runs a search (autocomplete or spell check).
        # Saves the query and the current time.
        # If we've hit the cap, drop the oldest entry first (index 0).
        if len(self.history) >= self.max_entries:
            self.history.pop(0)     # remove the oldest entry to make room
        timestamp = datetime.now().strftime("%H:%M:%S")   # e.g. "14:32:07"
        self.history.append((query, timestamp))            # append to the end

    def show(self):
        # Prints all recorded searches, numbered, with timestamps.
        # Returns False if nothing has been searched yet.
        if not self.history:
            return False
        print("Output: Search History")
        for i, (query, ts) in enumerate(self.history, start=1):
            # enumerate(start=1) so numbering starts at 1, not 0
            print(f"  [{i}] {ts}  ->  {query}")
        print()
        return True

    def get(self, index):
        # Returns the query string at position `index` (1-based, matching show()).
        # Used by the "history <number>" command to re-run a past query.
        # Returns None if the index is out of range.
        if 1 <= index <= len(self.history):
            return self.history[index - 1][0]   # [0] gets the query string, not the timestamp
        return None

    def clear(self):
        # Wipes all history entries.
        self.history = []


#--> Spell Correction using Levenshtein Distance:
#    Levenshtein Distance: Algorithm which measures similarity between 2 words by calculating 
#                          minimum number of single charachter edits (insertion,deletion,substitution)
def levenshtein_distance(word1,word2):
    m = len(word1)
    n = len(word2)

    # Creating a (m+1)x(n+1) matrix
    D=[0]*(m+1)
    for i in range (m+1):
        D[i]=[0]*(n+1)

    # Base case:
    for i in range (m+1):
        D[i][0]= i   # left edge: 0, 1, 2, 3... --> it costs i deletions to go from word1 to empty string 
    for j in range (n+1):
        D[0][j]= j   # top edge: 0, 1, 2, 3... --> it costs j insertions to go from empty string to word2

    #Fillinf the table:
    for i in range (1,m+1):
        for j in range (1,n+1):
            if word1[i-1]==word2[j-1]:
                D[i][j]= D[i-1][j-1]   #Matching characters so no cost
            else:
                D[i][j]= 1+ min(D[i-1][j],D[i][j-1],D[i-1][j-1])  #(insertion,deletion,substitution)

    return D[m][n]


#--> Spell Correction: Given an input with no matching prefix, find the closest word in the Trie by edit distance.
def spell_correct(input, trie, max_suggestions=5, max_distance=None):

    if max_distance is None:
        query_len = len(input)
        if query_len <= 3:
            max_distance = 1
        elif query_len <= 6:
            max_distance = 2
        else:
            max_distance = 3

    all_words = trie.get_all_words()
    possible = []
    seen = set()   # avoid adding the same word twice

    for word in all_words:

        # --- Check 1: typo vs full word (same as before) ---
        dist = levenshtein_distance(input, word)
        if dist <= max_distance and word not in seen:
            possible.append((word, dist, len(word)))   # added word length as 3rd value
            seen.add(word)

        # --- Check 2: typo vs every prefix of this word ---
        # e.g. for "algorithm" we check "alg", "algo", "algor", "algori" ...
        # This catches cases where the user mistyped a PREFIX, not a full word
        for end in range(len(input), len(word) + 1):   # only prefixes >= query length
            prefix = word[:end]
            if prefix in seen:
                continue
            dist = levenshtein_distance(input, prefix)
            if dist <= max_distance:
                possible.append((word, dist, len(word)))   # suggest the FULL word, not just prefix
                seen.add(word)
                break   # one match per word is enough

    # Sort by: edit distance first, then word length (shorter = more likely what user wanted)
    possible.sort(key=lambda x: (x[0], x[2]))  # x[0]=dist, x[2]=word length

    # Return only (word, dist) — drop the length, it was just for sorting
    return [(word, dist) for word, dist, length in possible[:max_suggestions]]

def load_dictionary(trie, filepath):
    
    try:
        with open(filepath, "r") as f:
            words = []
            for line in f:
                line = line.strip()
                if line:
                    words.append(line.lower())

        for entry in words:
            parts = entry.split(",")      # splits "algorithm,125" into ["algorithm", "125"]
            word = parts[0].strip()       # gets the word
            
            if len(parts) == 2:           # if a frequency was provided
                freq = int(parts[1].strip())   # convert "125" to 125
            else:
                freq = 10                 # default if no frequency given
            
            for _ in range(freq):
                trie.insert(word)

        return len(words)
    except FileNotFoundError:
        print(f"  Warning: '{filepath}' not found. Skipping.\n")
        return 0
    



# ----------------------------------------------------------------
# PART 4: THE COMMAND-LINE INTERFACE (CLI)
# ----------------------------------------------------------------
# This is where the user actually interacts with SearchX.
 
def print_banner():
    print("=" * 55)
    print("       SearchX - Intelligent Autocomplete Engine")
    print("             DSA Project | Trie + Levenshtein")
    print("=" * 55)
 
 
def main():
    trie = Trie()
    history = SearchHistory()   # create one history tracker for this session

    print_banner()
    print("\n  Loading word list...")
 
    # ── Default words pre-loaded into the engine ──────────────
    default_words = [
        ("algorithm", 125), ("algebra", 83), ("alignment", 27),
        ("alpha", 60),      ("also", 45),    ("alter", 12),
        ("binary", 90),     ("bubble", 55),  ("breadth", 33),
        ("boolean", 70),    ("balance", 20),
        ("search", 110),    ("sort", 95),    ("stack", 88),
        ("string", 77),     ("structure", 40),
        ("data", 100),      ("dynamic", 65), ("depth", 48),
        ("delete", 30),     ("duplicate", 15),
        ("graph", 85),      ("greedy", 50),  ("grid", 25),
        ("hash", 92),       ("heap", 60),    ("heuristic", 18),
        ("insert", 75),     ("index", 55),   ("iteration", 38),
        ("linked", 80),     ("list", 95),    ("loop", 70),
        ("merge", 60),      ("matrix", 45),  ("map", 88),
        ("node", 100),      ("null", 72),
        ("queue", 85),      ("query", 50),
        ("recursion", 68),  ("root", 55),    ("runtime", 42),
        ("tree", 110),      ("trie", 95),    ("traversal", 60),
        ("vertex", 40),     ("vector", 55),
    ]
 
    for word, freq in default_words:
        for _ in range(freq):          # insert 'freq' times to set frequency
            trie.insert(word)
 
    loaded = load_dictionary(trie, "dictionary.txt")
    if loaded:
        print(f"  Loaded {loaded} words from dictionary!\n")
 
    # ── Main interaction loop ──────────────────────────────────
    print("  Just type a prefix to search!")
    print("  Other commands:\n   1. insert <word> \n   2. index <text> \n   3. check <word> \n   4. history \n   5. history <index> \n   6. history clear \n   7. quit\n")
 
    while True:
        try:
            query = input('Input: ').strip().strip('"')
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break
 
        if not query:
            continue
 
        # ── QUIT ─────────────────────────────────────────────
        if query.lower() in ("quit", "exit"):
            print("Goodbye!")
            break
 
        # ── INSERT ────────────────────────────────────────────
        elif query.lower().startswith("insert "):
            word = query[7:].strip()
            trie.insert(word)
            print(f'Output: "{word}" added successfully.\n')
 
        # ── INDEX ─────────────────────────────────────────────
        elif query.lower().startswith("index "):
            text = query[6:].strip()
            count = index_text(trie, text)
            print(f'Output: {count} word(s) indexed successfully.\n')
 
        # ── HISTORY ───────────────────────────────────────────
        elif query.lower() == "history clear":
            # Wipes all recorded searches.
            history.clear()
            print("Output: History cleared.\n")

        elif query.lower().startswith("history "):
            # "history <n>" re-runs the nth past search.
            # Split off the part after "history " and try to parse it as an int.
            arg = query[8:].strip()
            try:
                idx = int(arg)          # convert "3" -> 3
                past_query = history.get(idx)   # look up that entry
                if past_query is None:
                    print(f"Output: No history entry #{idx}.\n")
                else:
                    # Re-run exactly as if the user had typed it fresh.
                    print(f"  (Re-running: {past_query})")
                    results = trie.autocomplete(past_query)
                    history.record(past_query)   # re-running still counts as a new record
                    if results:
                        print("Output:")
                        for word, freq in results[:5]:
                            print(f"  {word} ({freq} times)")
                        print()
                    else:
                        suggestions = spell_correct(past_query, trie)
                        if suggestions:
                            print("Output: No match found. Did you mean?")
                            for word, dist in suggestions:
                                print(f"  {word} (edit distance: {dist})")
                            print()
                        else:
                            print(f'Output: No results found for "{past_query}".\n')
            except ValueError:
                # int() failed — the user typed something like "history abc"
                print("Output: Usage: history <number>  or  history clear\n")

        elif query.lower() == "history":
            # "history" alone lists all past searches.
            if not history.show():
                print("Output: No searches recorded yet.\n")

        # ── CHECK ─────────────────────────────────────────────
        elif query.lower().startswith("check "):
            word = query[6:].strip()
            found = trie.search(word)
            if found:
                print(f'Output: "{word}" EXISTS in the engine.\n')
            else:
                print(f'Output: "{word}" does NOT exist.\n')
 
        # ── AUTOCOMPLETE (default) ────────────────────────────
        else:
            results = trie.autocomplete(query)
            history.record(query)   # record every real search (not commands like insert/check)
 
            if results:
                print(f'Output:')
                for word, freq in results[:5]:
                    print(f"{word} ({freq} times)")
                print()
            else:
                suggestions = spell_correct(query, trie)
                if suggestions:
                    print("Output: No match found. Did you mean?")
                    for word, dist in suggestions:
                        print(f"  {word} (edit distance: {dist})")
                    print()
                else:
                    print(f'Output: No results found for "{query}".\n')
 
 
# Standard Python entry point
if __name__ == "__main__":
    main()

