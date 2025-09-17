from flask import Flask, render_template, flash, request, redirect, url_for, send_from_directory
from werkzeug.utils import secure_filename
import os
import getpass
import json
import os
import openai
from dotenv import load_dotenv
import numpy as np
import langchain_openai
from langchain_openai import ChatOpenAI
import PyPDF2
import re
import string
import json
import pandas as pd
from langchain_core.prompts import ChatPromptTemplate
import json
from langchain_core.messages.utils import get_buffer_string
import sqlite3
import csv

load_dotenv()

llm_openai = ChatOpenAI(

)

genre = ''


def initial_prompt(file):
    prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                """

                You are simple bot that takes in a file provided by the user and prints out manga recommendations you think the user would be
                interested in. These recommendations should be presented in a way that can be used to fine tune the data afterwords.

                """
            ),
            ("human", "{user_input}"),
            ("ai", "{initial_rec_p}"),
        ]

    )

    initial_file_recommendations, url_for_recommendations = initial_rec_p(file)

    # test = llm.invoke(prompt.format(user_input=initial_file, initial_rec=initial_file_recommendations))

    chain = prompt | llm_openai
    test = chain.invoke({
        "user_input": file,
        "initial_rec_p": initial_file_recommendations
    })

    # print('this is what is in test: ')
    # print()
    # print(test)

    return initial_file_recommendations, url_for_recommendations


def initial_rec_p(file):
    MAL_Manga_Dataset = pd.read_csv('manga.csv')

    global genre


    # print('Checkpoint 1')
    # Construct the prompt for the LLM


    prompt = f"""

        You are being given a csv file. That file will contain a list of manga that has been rated by the user on a 1 to 10 score based on
        if they liked the manga or not. 
        
        {file}
        
        You are responsible for providing the user with 10 manga they may be interested in based off of the genre 
        they are interested in reading. If the genres varialbe is not empty and contains a list of selected genres 
        adjust the recommendatioons based off of what the user is looking for. If it is not empty just provide a list 
        of manga recommendations you think the user will be most interested in based off what they read and what is 
        available as far as what they haven't read:
        
        {genre}

        You are required to provide a list of 10 different manga based that you would think the user would be intersted in. Below is a dataset containing
        several different mangas from a datset if you need titles to look at:

        {MAL_Manga_Dataset}       
        
        I expect 10 different and unique manga recommendations in the following structure

        {{ "messages": [ {{"role": "system", "content": "You are a recommendation bot tasked with recommending manga 
        you think would be relevant towards the user"}}, {{"role": "user", "content": "I want manga recommendations 
        focused on the action genre"}}, {{"role": "assistant", "content": "Berserk- Guts, a former mercenary now 
        known as the "Black Swordsman," is out for revenge. After a tumultuous childhood, he finally finds someone he 
        respects and believes he can trust, only to have everything fall apart when this person takes away everything 
        important to Guts for the purpose of fulfilling his own desires. Now marked for death, Guts becomes condemned 
        to a fate in which he is relentlessly pursued by demonic beings. Setting out on a dreadful quest riddled with 
        misfortune, Guts, armed with a massive sword and monstrous strength, will let nothing stop him, 
        not even death itself, until he is finally able to take the head of the one who stripped him and his loved 
        one of their humanity score: 9.47 URL: https://anilist.co/search/manga?search=berserk"}} ] }}

        """

    AI_Prompt = llm_openai.invoke(prompt)

    list_prompt = f"""
            you generated recommendations previously in the following variable:

            {AI_Prompt}

            Take the manga recommendation names provided in that variable and provide a list of strings of the recommended mangas. one line per recommendation.
            Just return the manga recommendations themselves. for example if I wanted action related mangas just generate a list like this:
            
            Berserk
            Black Clover
            Burning  Effect
            etc.
            
            I just need the titles returned
             
        """

    list_prompt = f"""
            you generated recommendations previously in the following variable:

            {AI_Prompt}

            Take the manga recommendation names provided in that variable and provide a list of strings of the recommended mangas. one line per recommendation.
            Just return the manga recommendations themselves. for example if I wanted action related mangas just generate a list like this:

            Berserk
            Black Clover
            Burning  Effect
            etc.

            I just need the titles returned

        """
    url_prompt = f"""
                you generated recommendations previously in the following variable:

                {AI_Prompt}

                Take the manga recommendation names provided in that variable and provide a list of strings of the urls that reperesent
                the search queries of each manga recommendation. one line per recommendation.
                Just return the URLs for the recommendations themselves themselves. for example if I wanted action related mangas just generate a list like this:

                https://anilist.co/search/manga?search=berserk
                https://anilist.co/search/manga?search=Black%20Clover
                https://anilist.co/search/manga?search=Burning%20effect
                etc.

                I just need the titles returned

            """

    list_response = llm_openai.invoke(list_prompt)
    url_response = llm_openai.invoke(url_prompt)
    list_response_content = list_response.content
    url_response_content = url_response.content

    return list_response_content, url_response_content




app = Flask(__name__)

currentlocation = os.path.dirname(os.path.abspath(__file__))

def password_check(password):
    """
        Verify the strength of 'password'
        Returns a dict indicating the wrong criteria
        A password is considered strong if:
            8 characters length or more
            1 digit or more
            1 symbol or more
            1 uppercase letter or more
            1 lowercase letter or more
        """

    # calculating the length
    length_error = len(password) < 8

    # searching for digits
    digit_error = re.search(r"\d", password) is None

    # searching for uppercase
    uppercase_error = re.search(r"[A-Z]", password) is None

    # searching for lowercase
    lowercase_error = re.search(r"[a-z]", password) is None

    # searching for symbols
    symbol_error = re.search(r"\W", password) is None

    # overall result
    password_ok = not (length_error or digit_error or uppercase_error or lowercase_error or symbol_error)

    return {
        'password_ok': password_ok,
        'length_error': length_error,
        'digit_error': digit_error,
        'uppercase_error': uppercase_error,
        'lowercase_error': lowercase_error,
        'symbol_error': symbol_error,
    }

def most_frequent(List):
    return max(set(List), key=List.count)

@app.route('/')
def index():
    return render_template('Anime Rec Profile Creation.html')


@app.route('/login', methods=["POST"])
def login():
    '''
    Function is used to log in to the website

    '''

    UN = request.form['Username']
    PW = request.form['Password']
    # DP = request.form['ProfilePicture']

    sqlconnection = sqlite3.Connection(currentlocation + "/UserLogin.db")
    cursor = sqlconnection.cursor()

    query1 = "SELECT Username, Password From UserLogin WHERE Username = ? AND Password = ?"

    rows = cursor.execute(query1, (UN, PW))

    user = cursor.fetchone()

    if user:
        query2 = "SELECT ProfilePicture FROM UserLogin WHERE Username = ?"
        cursor.execute(query2, (UN,))
        file = cursor.fetchone()

        if file:
            # profile_pic = url_for('static', filename='ProfilePicture/' + file[0])
            filename = file[0]
            profile_pic = url_for('static', filename=filename)
            return render_template('Anime Rec Home Page.html', profile_pic=profile_pic)
    else:
        return redirect('/register')


@app.route('/register', methods=['GET', 'POST'])
def register():
    '''
    Funciton is used to create a user profile
    They are required to provide a username a password and a profile picture
    :return:
    '''


    if request.method == "POST":
        print('Checkpoint 1 for register')
        desired_username = request.form['Username']
        desired_password = request.form['Password']
        desired_picture = request.files['ProfilePicture']

        sqlconnection = sqlite3.Connection(currentlocation + "/UserLogin.db")
        cursor = sqlconnection.cursor()

        print('sql connection: ', sqlconnection)

        query1 = "INSERT INTO UserLogin (Username, Password, ProfilePicture) VALUES(?, ?, ?)"
        desired_picture.save(f"static/ProfilePicture/{secure_filename(desired_picture.filename)}")
        desired_picture_destination = (f"ProfilePicture/{secure_filename(desired_picture.filename)}")
        cursor.execute(query1, (desired_username, desired_password, desired_picture_destination))

        sqlconnection.commit()
        return redirect("/")
    return render_template("login signup.html")


upload_folder = 'C:/Users/Uriah/WebstormProjects/Anime Recommendations Website/upload_data'
allowed_extensions = {'xml', 'csv'}


def allowed_file(filename):
    return '.' in filename and \
        filename.rsplit('.', 1)[1].lower() in allowed_extensions


@app.route('/GenreSelect', methods=['GET', 'POST'])
def SelectGenre():
    global genre
    if request.method == 'POST':
        genre = request.form.getlist('genres')
        return '', 204


@app.route('/HomePage', methods=['GET', 'POST'])
def HomePage():
    global url_of_recommendations
    initial_file_recommendations = []
    url_for_recommendations = []
    list_of_recommendations = []
    if request.method == 'POST':

        if 'file' not in request.files:
            flash('No file part')
            return redirect(request.url)
        file = request.files['file']
        df = pd.read_csv(file, usecols = ['Genres','Score'])
        user_genres = df['Genres']
        user_scores = df['Score']
        avg_user_scores = sum(user_scores) / len(user_scores)
        favorite_genres = most_frequent(user_genres)




        initial_file_recommendations, url_for_recommendations = initial_prompt(file)

        if file.filename == '':
            flash('No selected file')
            return redirect(request.url)
        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            file.save(os.path.join(app.config['upload_folder'], filename))

        # print('Here is what is contained in initial file recommendations variable: ', initial_file_recommendations)
        # print(" ")
        list_of_recommendations = re.split(r'\n', initial_file_recommendations)
        url_of_recommendations = re.split(r'\n', url_for_recommendations)
        paired = zip(list_of_recommendations, url_of_recommendations)
        # print('Here is what is contained in list of recommendations variable: ', list_of_recommendations)
        # for i in list_of_recommendations:
        #  print('This is the recommendation: ', i)
        #  print(' ')

    return render_template('Anime Rec Home Page.html', paired = paired, favorite_genres = favorite_genres, avg_user_scores = avg_user_scores)


@app.route('/uploads/<name>')
def download_file(name):
    return send_from_directory(app.config["upload_folder"], name)


if __name__ == '__main__':
    app.config['upload_folder'] = upload_folder
    app.run(debug=True)

