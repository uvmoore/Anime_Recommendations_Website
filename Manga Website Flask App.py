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

load_dotenv()


llm_openai = ChatOpenAI(
    model="gpt-4o-mini",
    temperature=0,
    max_tokens=None,
    timeout=None,
    max_retries=2,
    api_key= ,
    # if you prefer to pass api key in directly instaed of using env vars
    # base_url="...",
    # organization="...",
    # other params...
)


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

    initial_file_recommendations = initial_rec_p(file)

    # test = llm.invoke(prompt.format(user_input=initial_file, initial_rec=initial_file_recommendations))

    chain = prompt | llm_openai
    test = chain.invoke({
        "user_input": file,
        "initial_rec_p": initial_file_recommendations
    })

    # print('this is what is in test: ')
    # print()
    # print(test)

    return initial_file_recommendations


def initial_rec_p(file):
    MAL_Manga_Dataset = pd.read_csv('manga.csv')

    # Drop the specified columns

    # print('Checkpoint 1')
    # Construct the prompt for the LLM
    prompt = f"""

        You are being given a csv file. That file will contain a list of manga that has been rated by the user on a 1 to 10 score based on
        if they liked the manga or not. You are responsible for providing the user with 10 manga they may be interested in based off of the
        genre they are interested in reading:
        
        {file}


        You are required to provide a list of 10 different manga based that you would think the user would be intersted in. Below is a dataset containing
        several different mangas from a datset if you need titles to look at:

        {MAL_Manga_Dataset}       
        
        I expect 10 different and unique manga recommendations in the following structure

        {{
          "messages": [
          {{"role": "system", "content": "You are a recommendation bot tasked with recommending manga you think would be relevant towards the user"}},
          {{"role": "user", "content": "I want manga recommendations focused on the action genre"}},
          {{"role": "assistant", "content": "Berserk"}}
          ]
        }}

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

    list_response = llm_openai.invoke(list_prompt)
    list_response_content = list_response.content

    # print('This is what list prompt contains: ')
    # print(" ")
    # print(list_response_content)

    return list_response_content

    # prompt = ChatPromptTemplate.from_messages(
    #   [
    #      (
    #         "system",
    #     """

    #       You are simple bot that takes in a file provided by the user and prints out manga recommendations you think the user would be
    #   interested in. These recommendations should be presented in a way that can be used to fine tune the data afterwords.

    #      """
    # ),
    #  ("human", "{user_input}"),
    # ("ai", "{initial_rec_p}"),
    # ]

    # )


app = Flask(__name__)

currentlocation = os.path.dirname(os.path.abspath(__file__))

genre = []



@app.route('/')
def index():
    return render_template('Anime Rec Profile Creation.html')


@app.route('/login', methods=["POST"])
def login():
    UN = request.form['Username']
    PW = request.form['Password']

    sqlconnection = sqlite3.Connection(currentlocation + "/UserLogin.db")
    cursor = sqlconnection.cursor()

    query1 = "SELECT Username, Password From UserLogin WHERE Username = ? AND Password = ?"

    rows = cursor.execute(query1, (UN, PW))
    rows = rows.fetchall()
    if len(rows) == 1:
        return render_template('Anime Rec Home Page.html')
    else:
        return redirect('/register')


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == "POST":
        print('Checkpoint 1 for register')
        desired_username = request.form['Username']
        desired_password = request.form['Password']

        sqlconnection = sqlite3.Connection(currentlocation + "/UserLogin.db")
        cursor = sqlconnection.cursor()

        print('sql connection: ', sqlconnection)

        query1 = "INSERT INTO UserLogin (Username, Password) VALUES(?, ?)"
        cursor.execute(query1, (desired_username, desired_password))
        sqlconnection.commit()
        return redirect("/")
    return render_template("login signup.html")

upload_folder = 'C:/Users/Uriah/WebstormProjects/Anime Recommendations Website/upload_data'
allowed_extensions = {'xml', 'csv'}


def allowed_file(filename):
    return '.' in filename and \
        filename.rsplit('.', 1)[1].lower() in allowed_extensions

@app.route('/GenreSelect', methods=['GET','POST'])
def SelectGenre():
    if request.method == 'POST':
        print('')


@app.route('/HomePage', methods=['GET', 'POST'])
def HomePage():
    initial_file_recommendations = []
    list_of_recommendations = []
    if request.method == 'POST':

        if 'file' not in request.files:
            flash('No file part')
            return redirect(request.url)
        file = request.files['file']
        initial_file_recommendations = initial_prompt(file)

        if file.filename == '':
            flash('No selected file')
            return redirect(request.url)
        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            file.save(os.path.join(app.config['upload_folder'], filename))

        # print('Here is what is contained in initial file recommendations variable: ', initial_file_recommendations)
        # print(" ")
        list_of_recommendations = re.split(r'\n', initial_file_recommendations)
        # print('Here is what is contained in list of recommendations variable: ', list_of_recommendations)
        # for i in list_of_recommendations:
        #  print('This is the recommendation: ', i)
        #  print(' ')

    return render_template('Anime Rec Home Page.html', initial_file_recommendations=list_of_recommendations)


@app.route('/uploads/<name>')
def download_file(name):
    return send_from_directory(app.config["upload_folder"], name)


if __name__ == '__main__':
    app.config['upload_folder'] = upload_folder
    app.run(debug=True)
